"""Containerized pull-based deployer, separate from the public simulator."""
import argparse
from datetime import datetime, timezone
import fcntl
import io
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import subprocess
import tarfile
import time

REPOSITORY = 'git@github.com:UILPX/ECE445.git'
BRANCH = 'UILPX'
PROJECT = 'ece445-simulator'


def run(args, *, env=None, timeout=600, binary=False):
    result = subprocess.run(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=timeout, check=False)
    if result.returncode:
        detail = (result.stderr or result.stdout).decode(errors='replace')[-6000:]
        raise RuntimeError(f'{args[0]} exited {result.returncode}: {detail}')
    return result.stdout if binary else result.stdout.decode().strip()


def write_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def unpack(archive, destination):
    """Git source only: reject links and paths escaping the release directory."""
    destination.mkdir(parents=True, exist_ok=True)
    root = destination.resolve()
    with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
        for member in bundle.getmembers():
            target = (root / member.name).resolve()
            if not target.is_relative_to(root) or not (member.isfile() or member.isdir()):
                raise ValueError('Unsupported archive entry')
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(bundle.extractfile(member).read())
                target.chmod(0o644)
    for directory in (root, *[p for p in root.rglob('*') if p.is_dir()]):
        directory.chmod(0o755)


def compose(deployment):
    env = dict(os.environ, SIMULATOR_IMAGE=deployment['image'])
    return run(['docker', 'compose', '-p', PROJECT, '-f',
                str(Path(deployment['release']) / 'compose.yaml'),
                'up', '-d', '--no-build', '--wait', '--wait-timeout', '90'], env=env, timeout=180)


def update(root, retry=False):
    state_path = root / 'auto-update-state.json'
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    state['checked_at'] = datetime.now(timezone.utc).isoformat()
    repo = root / 'source.git'
    if not repo.exists():
        run(['git', 'clone', '--bare', '--depth=1', '--filter=blob:none', '--single-branch',
             '--branch', BRANCH, REPOSITORY, str(repo)])
    run(['git', '-C', str(repo), 'fetch', '--depth=1', 'origin',
         f'+refs/heads/{BRANCH}:refs/remotes/origin/{BRANCH}'], timeout=180)
    commit = run(['git', '-C', str(repo), 'rev-parse', f'refs/remotes/origin/{BRANCH}'])
    tree = run(['git', '-C', str(repo), 'rev-parse', f'{commit}:simulator'])
    state['remote_commit'] = commit
    current = state.get('deployment')
    if current and current.get('tree') == tree:
        state['status'] = 'current'
        write_json(state_path, state)
        return state
    if state.get('failed_commit') == commit and not retry:
        write_json(state_path, state)
        return state
    if current is None:
        # Preserve the already-running manual deployment as the first rollback.
        current = {'commit': (root / 'DEPLOYED_COMMIT').read_text().strip(),
                   'image': run(['docker', 'inspect', PROJECT, '--format', '{{.Image}}']),
                   'release': str(root)}
        state['deployment'] = current
        if current['commit'] == commit:
            current['tree'] = tree
            state['status'] = 'current'
            write_json(state_path, state)
            return state
    release = root / 'releases' / commit
    candidate = {'commit': commit, 'tree': tree,
                 'image': f'local/ece445-simulator:{commit}', 'release': str(release)}
    switched = False
    try:
        logging.info('Building %s', commit)
        archive = run(['git', '-C', str(repo), 'archive', f'{commit}:simulator'], binary=True)
        unpack(archive, release)
        run(['docker', 'build', '--tag', candidate['image'], str(release)], timeout=900)
        # The candidate runs its own tests without network access or production mounts.
        run(['docker', 'run', '--rm', '--network', 'none', '--read-only',
             '--tmpfs', '/tmp:size=32m,mode=1777', '--cap-drop', 'ALL',
             '--security-opt', 'no-new-privileges:true', '--memory', '512m',
             '--cpus', '2', '--pids-limit', '64', '--user', '65534:65534',
             '--mount', f'type=bind,source={release / "tests"},target=/app/tests,readonly',
             '--mount', f'type=bind,source={release / "deploy"},target=/app/deploy,readonly',
             candidate['image'], 'python', '-m', 'unittest', 'discover', '-s', 'tests', '-q'], timeout=600)
        logging.info('Tests passed for %s; replacing service', commit)
        switched = True
        compose(candidate)
        # The updater shares the app network; the public port remains loopback-only.
        run(['curl', '--fail', '--silent', '--show-error', '--max-time', '10',
             'http://ece445-simulator:8000/healthz'], timeout=15)
        state.update(status='deployed', deployment=candidate, previous=current,
                     deployed_at=datetime.now(timezone.utc).isoformat())
        state.pop('failed_commit', None)
        state.pop('error', None)
        (root / 'DEPLOYED_COMMIT').write_text(commit + '\n')
        logging.info('Deployed %s', commit)
    except Exception as exc:
        state.update(status='failed', failed_commit=commit, error=str(exc)[-6000:])
        logging.exception('Deployment failed for %s', commit)
        if switched:
            try:
                compose(current)
                state['status'] = 'rolled_back'
                logging.info('Rolled back to %s', current['commit'])
            except Exception as rollback_error:
                state['status'] = 'rollback_failed'
                state['rollback_error'] = str(rollback_error)[-6000:]
                logging.exception('Rollback failed')
        write_json(state_path, state)
        raise
    write_json(state_path, state)
    return state


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--retry', action='store_true')
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / 'compose.yaml').is_file():
        parser.error('root must be the existing simulator deployment directory')
    handler = RotatingFileHandler(root / 'auto-update.log', maxBytes=2_000_000, backupCount=3)
    logging.basicConfig(level=logging.INFO, handlers=[handler],
                        format='%(asctime)s %(levelname)s %(message)s')
    with (root / '.auto-update.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        while True:
            try:
                result = update(root, args.retry)
                success = result['status'] in ('current', 'deployed')
            except Exception:
                logging.exception('Update check failed')
                success = False
            if not args.watch:
                raise SystemExit(0 if success else 1)
            time.sleep(60)


if __name__ == '__main__':
    main()
