"""Deployment failure paths run without Docker, SSH or network access."""
import importlib.util
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

if os.name == 'posix':
    path = Path(__file__).resolve().parents[1] / 'deploy' / 'auto_update.py'
    spec = importlib.util.spec_from_file_location('auto_update', path)
    updater = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(updater)


@unittest.skipUnless(os.name == 'posix', 'Linux deployment controller uses flock')
class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'source.git').mkdir()
        self.current = {'commit': 'old', 'tree': 'old-tree', 'image': 'old-image',
                        'release': str(self.root / 'old')}
        updater.write_json(self.root / 'auto-update-state.json', {'deployment': self.current})
        self.commands = []
        # Expected failure cases should not pollute the regression runner's log.
        logger = patch.object(updater.logging, 'exception')
        logger.start()
        self.addCleanup(logger.stop)

    def fake_run(self, args, **kwargs):
        self.commands.append(args)
        if 'rev-parse' in args:
            return 'new-tree' if args[-1].endswith(':simulator') else 'new'
        if 'archive' in args:
            return b''
        return ''

    def state(self):
        return json.loads((self.root / 'auto-update-state.json').read_text())

    def test_unchanged_tree_never_builds(self):
        self.current['tree'] = 'new-tree'
        updater.write_json(self.root / 'auto-update-state.json', {'deployment': self.current})
        with patch.object(updater, 'run', side_effect=self.fake_run):
            result = updater.update(self.root)
        self.assertEqual(result['status'], 'current')
        self.assertFalse(any(cmd[0] == 'docker' for cmd in self.commands))

    def test_failed_tests_leave_running_service_untouched(self):
        def run(args, **kwargs):
            if args[:2] == ['docker', 'run']:
                raise RuntimeError('Regression test failed')
            return self.fake_run(args, **kwargs)
        with patch.object(updater, 'run', side_effect=run), \
                patch.object(updater, 'unpack'), patch.object(updater, 'compose') as compose:
            with self.assertRaises(RuntimeError):
                updater.update(self.root)
            compose.assert_not_called()
        self.assertEqual(self.state()['deployment'], self.current)
        self.assertEqual(self.state()['failed_commit'], 'new')

    def test_failed_switch_restores_previous_release(self):
        with patch.object(updater, 'run', side_effect=self.fake_run), \
                patch.object(updater, 'unpack'), \
                patch.object(updater, 'compose', side_effect=[RuntimeError('Unhealthy'), '']) as compose:
            with self.assertRaises(RuntimeError):
                updater.update(self.root)
        self.assertEqual(compose.call_args_list[-1].args[0], self.current)
        self.assertEqual(self.state()['status'], 'rolled_back')
        self.assertEqual(self.state()['deployment'], self.current)

    def test_success_records_new_release_and_rollback(self):
        with patch.object(updater, 'run', side_effect=self.fake_run), \
                patch.object(updater, 'unpack'), patch.object(updater, 'compose'):
            result = updater.update(self.root)
        self.assertEqual(result['deployment']['commit'], 'new')
        self.assertEqual(result['previous'], self.current)
        self.assertEqual((self.root / 'DEPLOYED_COMMIT').read_text().strip(), 'new')

    def test_failed_commit_is_not_rebuilt_until_retry(self):
        updater.write_json(self.root / 'auto-update-state.json',
                           {'deployment': self.current, 'failed_commit': 'new', 'status': 'failed'})
        with patch.object(updater, 'run', side_effect=self.fake_run):
            result = updater.update(self.root)
        self.assertEqual(result['status'], 'failed')
        self.assertFalse(any(cmd[0] == 'docker' for cmd in self.commands))

    def test_archive_cannot_escape_release(self):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode='w') as archive:
            entry = tarfile.TarInfo('../escaped')
            entry.size = 1
            archive.addfile(entry, io.BytesIO(b'x'))
        with self.assertRaises(ValueError):
            updater.unpack(data.getvalue(), self.root / 'release')
        self.assertFalse((self.root / 'escaped').exists())
