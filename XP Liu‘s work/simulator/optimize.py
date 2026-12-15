"""Offline paired simulation search; never modifies defaults or deploys a model.

Run from simulator/: python optimize.py --output experiments/search-20261102
Replay any stored case with --replay CASE_ID --profile baseline|candidate.
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, replace
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
import time

from model import Config
from simulation import Simulation

BASELINE = {'kp_distance': .8, 'kp_heading': 2.5}
KINDS = ['straight', 'arc', 's_curve', 'stop_go',
         'manual_left', 'manual_right', 'pivot_left', 'pivot_right']


def packet(x=0., rt=0.):
    return {'connected': True, 'axes': [x, 0., 0., 0.], 'triggers': [0., rt],
            'buttons': {'a': False, 'b': False, 'start': False, 'rb': False}, 'packet': 1}


def make_cases(split, count):
    rng = random.Random(9271 if split == 'train' else 18397)
    cases = []
    for i in range(count):
        kind = KINDS[i % len(KINDS)]
        fast = kind not in ('straight', 'arc')
        config = dict(scenario='gamepad' if '_' in kind and kind != 's_curve' and kind != 'stop_go' else kind,
                      seed=(2000 if split == 'train' else 10000) + i,
                      leader_speed=.3 if fast else .06,
                      max_wheel_speed=.5 if fast else .1, gamepad_turn_rate=1.2 if fast else .5)
        # First training block preserves exact nominal cases; all other cases vary
        # the plant independently of the estimator's fixed noise assumptions.
        if split != 'train' or i >= len(KINDS):
            config.update(motor_tau=rng.uniform(.06, .22), slip=rng.uniform(0, .015),
                          encoder_scale=rng.uniform(-.015, .015),
                          initial_lateral=rng.uniform(-.12, .12), initial_yaw=rng.uniform(-12, 12),
                          camera_sigma=rng.uniform(.004, .014), camera_bias=rng.uniform(-.004, .004),
                          camera_drop=rng.uniform(0, .08), camera_delay=rng.uniform(.04, .12),
                          uwb_sigma=rng.uniform(.02, .05), uwb_bias=rng.uniform(-.02, .02),
                          uwb_delay=rng.uniform(.02, .10), tof_bias=rng.uniform(-.003, .003),
                          wifi_delay=rng.uniform(.01, .05), wifi_drop=rng.uniform(0, .015))
        cases.append({'id': f'{split}-{i:03}', 'kind': kind, 'config': config,
                      'occlusion': [3., 4.5] if i % 3 == 2 else None, 'seconds': 48})
    return cases


def manual_input(case, t):
    side = -1 if case['kind'].endswith('left') else 1
    if t < 1 or t >= 8:
        return packet()
    if case['kind'].startswith('pivot'):
        return packet(x=side) if 3 <= t < 4.4 else packet(rt=.6)
    return packet(x=side*.65 if 3 <= t < 5 else 0., rt=.65)


def trial(case, profile, trace=False):
    started = time.perf_counter()
    sim = Simulation(Config(**case['config'], **profile))
    # The filter does not get to know randomized measurement noise or slip.
    nominal = Config()
    sim.filter.cfg = replace(sim.cfg, **{k: getattr(nominal, k) for k in
        ('camera_sigma', 'camera_angle_sigma', 'uwb_sigma', 'tof_sigma', 'encoder_sigma', 'slip')})
    manual = sim.cfg.scenario == 'gamepad'
    if manual:
        sim.set_gamepad(packet())
        sim.set_following(True)
    spin = distance = variation = 0.
    previous = sim.robots[1].pose()
    old_wheels = (0., 0.)
    for _ in range(round(case['seconds'] / .04)):
        if manual:
            sim.set_gamepad(manual_input(case, sim.t))
        interval = case['occlusion']
        sim.faults['vision'] = bool(interval and interval[0] <= sim.t < interval[1])
        sim.step(2)
        b = sim.robots[1]
        distance += math.hypot(b.x - previous[0], b.y - previous[1])
        previous = b.pose()
        spin += .04 * (abs((b.left+b.right)/2) < .005 and abs((b.right-b.left)/sim.cfg.track) > .15)
        variation += abs(b.left-old_wheels[0]) + abs(b.right-old_wheels[1])
        old_wheels = (b.left, b.right)
        if sim.collision:
            break
    passed = bool(sim.park_pass and not sim.collision and not sim.control.latched
                  and sim.metrics['position_error'] <= .05 and sim.metrics['heading_error'] <= 5)
    row = {'case': case['id'], 'kind': case['kind'], 'pass': passed,
           'collision': sim.collision, 'latched': sim.control.latched,
           'state': sim.control.state, 'reason': sim.control.reason,
           'parking_time': sim.park_time, 'position_error': sim.metrics['position_error'],
           'heading_error': sim.metrics['heading_error'], 'spin_seconds': spin,
           'path_m': distance, 'wheel_variation': variation,
           'wall_seconds': time.perf_counter()-started}
    # No improvement can come from changing the independent success criteria.
    row['cost'] = (10000*sim.collision + 1000*(not passed)
                   + (sim.park_time if passed else 30) + 2*spin + distance + .2*variation)
    if trace:
        row.update(events=sim.events, samples=sim.logs, case_definition=case, profile=profile)
    return row


def aggregate(rows):
    successful = [r for r in rows if r['pass']]
    return {'trials': len(rows), 'passes': len(successful),
            'collisions': sum(r['collision'] for r in rows),
            'mean_cost': statistics.mean(r['cost'] for r in rows),
            'mean_parking_seconds_successful': statistics.mean(r['parking_time'] for r in successful) if successful else None,
            'mean_spin_seconds': statistics.mean(r['spin_seconds'] for r in rows),
            'mean_path_m': statistics.mean(r['path_m'] for r in rows)}


def source_hash():
    return {p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
            for p in ('algorithm.py', 'model.py', 'simulation.py', 'planning.py', 'optimize.py')}


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--replay')
    parser.add_argument('--profile', choices=['baseline', 'candidate'], default='candidate')
    args = parser.parse_args()
    out = args.output
    if args.replay:
        manifest = json.loads((out/'manifest.json').read_text())
        result = json.loads((out/'result.json').read_text())
        case = next(c for c in manifest['cases'] if c['id'] == args.replay)
        profile = BASELINE if args.profile == 'baseline' else result['candidate']
        save(out/f'replay-{args.replay}-{args.profile}.json', trial(case, profile, trace=True))
        return
    out.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    train = make_cases('train', 24)
    holdout = make_cases('holdout', 48)
    profiles = [BASELINE] + [{'kp_distance': d, 'kp_heading': h}
                            for d in (.45, .65, .9, 1.15, 1.4) for h in (1.5, 2., 3., 4.)]
    save(out/'manifest.json', {'schema': 1, 'source_sha256': source_hash(),
                             'cases': train+holdout, 'profiles': profiles,
                             'selection': '8-case screening, best 5 plus baseline on 24 training cases; one final candidate on 48 untouched holdout cases',
                             'scope': 'Hypothetical dynamics; simulator-only gain search; no hardware claims'})
    cache = {}
    with ProcessPoolExecutor(max_workers=args.workers) as pool, (out/'trials.jsonl').open('w') as log:
        def batch(ids, cases, stage):
            jobs = {pool.submit(trial, case, profiles[i]): (i, case['id'])
                    for i in ids for case in cases if (i, case['id']) not in cache}
            total = len(jobs)
            print(f'{stage}: {total} trials queued', flush=True)
            for done, future in enumerate(as_completed(jobs), 1):
                key = jobs[future]
                row = future.result()
                cache[key] = row
                log.write(json.dumps({'profile_id': key[0], **row})+'\n')
                log.flush()
                if done % 12 == 0 or done == total:
                    print(f'{stage}: {done}/{total} elapsed={time.perf_counter()-started:.1f}s', flush=True)

        batch(range(len(profiles)), train[:8], 'screen')
        ranked = sorted(range(len(profiles)), key=lambda i: aggregate([cache[i,c['id']] for c in train[:8]])['mean_cost'])
        finalists = sorted(set([0]+ranked[:5]))
        batch(finalists, train, 'train')
        rank = sorted(finalists, key=lambda i: aggregate([cache[i,c['id']] for c in train])['mean_cost'])
        winner = rank[0]
        print(f'Selected profile {winner}: {profiles[winner]} before opening holdout', flush=True)
        batch(sorted(set([0, winner])), holdout, 'holdout')
    groups = {}
    for label, cases in [('train', train), ('holdout', holdout)]:
        a = [cache[0,c['id']] for c in cases]
        b = [cache[winner,c['id']] for c in cases]
        both = [(x,y) for x,y in zip(a,b) if x['pass'] and y['pass']]
        groups[label] = {'baseline': aggregate(a), 'candidate': aggregate(b),
                         'rescued': [x['case'] for x,y in zip(a,b) if not x['pass'] and y['pass']],
                         'regressed': [x['case'] for x,y in zip(a,b) if x['pass'] and not y['pass']],
                         'paired_successes': len(both),
                         'paired_parking_delta_seconds': statistics.mean(y['parking_time']-x['parking_time'] for x,y in both) if both else None}
    a,b = groups['holdout']['baseline'],groups['holdout']['candidate']
    eligible = (winner != 0 and b['collisions'] <= a['collisions'] and b['passes'] >= a['passes']
                and not groups['holdout']['regressed'] and b['mean_cost'] < a['mean_cost'])
    result = {'candidate': profiles[winner], 'candidate_id': winner, 'baseline': BASELINE,
              'eligible_for_review': eligible, 'groups': groups,
              'training_ranking': [{'profile': profiles[i], **aggregate([cache[i,c['id']] for c in train])} for i in rank],
              'total_trials': len(cache), 'elapsed_seconds': time.perf_counter()-started,
              'defaults_changed': False, 'deployed': False}
    save(out/'result.json', result)
    save(out/'candidate-config.json', profiles[winner])
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
