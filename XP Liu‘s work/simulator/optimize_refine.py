"""Gate gain search on recorded operator input, then open a fresh holdout set."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import statistics
import time

from optimize import BASELINE, aggregate, make_cases, save, source_hash, trial
from model import Config
from simulation import Simulation


def recorded(profile):
    trace = json.loads(Path('tests/fixtures/parking_timeout_input.json').read_text())
    config = dict(trace['config'])
    config.update(profile)
    sim = Simulation(Config(**config))
    changes = dict(trace['changes'])
    actions = {}
    for tick, enabled in trace['following_changes']:
        actions.setdefault(tick, []).append(enabled)
    packet = None
    while sim.tick < trace['end_tick']:
        for enabled in actions.get(sim.tick, []):
            sim.set_following(enabled)
        packet = changes.get(sim.tick, packet)
        if sim.tick % trace['input_period_ticks'] == 0:
            sim.set_gamepad(packet)
        sim.step()
        if sim.collision:
            break
    passed = (sim.park_pass and not sim.collision and not sim.control.latched
              and sim.control.state == 'COMPLETE' and sim.metrics['stopped_hold'] > 5
              and sim.metrics['position_error'] <= .05 and sim.metrics['heading_error'] <= 5)
    return {'pass': bool(passed), 'collision': sim.collision, 'tick': sim.tick,
            'state': sim.control.state, 'reason': sim.control.reason, **sim.metrics}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--holdout-offset', type=int, default=48)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    manifest = json.loads((args.source/'manifest.json').read_text())
    profiles = manifest['profiles']
    train = [c for c in manifest['cases'] if c['id'].startswith('train')]
    # The first 48 held-out cases were used in the rejected first round. Never
    # use them again for an independent performance claim.
    if args.holdout_offset < 48:
        parser.error('reserve the first 48 cases for the original search')
    holdout = make_cases('holdout', args.holdout_offset+48)[args.holdout_offset:]
    save(args.output/'manifest.json', {'source_sha256': source_hash(), 'source_run': str(args.source),
         'profiles': profiles, 'cases': train+holdout, 'recorded_fixture': 'tests/fixtures/parking_timeout_input.json',
         'selection': 'Only candidates passing the complete recorded trace are ranked on 24 training cases. One winner is tested on 48 previously unopened cases.'})
    cached = {}
    for line in (args.source/'trials.jsonl').read_text().splitlines():
        row = json.loads(line)
        if row['case'].startswith('train'):
            cached[row['profile_id'], row['case']] = row
    records = {}
    with ProcessPoolExecutor(max_workers=args.workers) as pool, (args.output/'trials.jsonl').open('w') as log:
        futures = {pool.submit(recorded, p): i for i,p in enumerate(profiles)}
        for future in as_completed(futures):
            i = futures[future]
            records[i] = future.result()
            print(f'Recorded gate {len(records)}/{len(profiles)} profile={i} pass={records[i]["pass"]}', flush=True)
        save(args.output/'recorded-gate.json', records)
        eligible = [i for i in range(len(profiles)) if records[i]['pass']]
        if 0 not in eligible:
            raise RuntimeError('Baseline no longer passes the recorded fixture')

        def batch(ids, cases, stage):
            futures = {pool.submit(trial,c,profiles[i]): (i,c['id'])
                       for i in ids for c in cases if (i,c['id']) not in cached}
            print(f'{stage}: {len(futures)} new trials', flush=True)
            for n,f in enumerate(as_completed(futures),1):
                key = futures[f]
                cached[key] = f.result()
                log.write(json.dumps({'profile_id': key[0], **cached[key]})+'\n');log.flush()
                if n % 12 == 0 or n == len(futures):
                    print(f'{stage}: {n}/{len(futures)} elapsed={time.perf_counter()-started:.1f}s', flush=True)

        batch(eligible,train,'training after recorded gate')
        ranking = sorted(eligible,key=lambda i: aggregate([cached[i,c['id']] for c in train])['mean_cost'])
        winner = ranking[0]
        print(f'Selected profile {winner}: {profiles[winner]} before fresh holdout',flush=True)
        batch(sorted(set([0,winner])),holdout,'fresh holdout')
    a = [cached[0,c['id']] for c in holdout]
    b = [cached[winner,c['id']] for c in holdout]
    both = [(x,y) for x,y in zip(a,b) if x['pass'] and y['pass']]
    regressed = [x['case'] for x,y in zip(a,b) if x['pass'] and not y['pass']]
    aa,bb = aggregate(a),aggregate(b)
    result = {'baseline': BASELINE, 'candidate': profiles[winner], 'candidate_id': winner,
              'eligible_for_review': winner != 0 and bb['collisions'] == 0 and not regressed and bb['mean_cost'] < aa['mean_cost'],
              'holdout': {'baseline': aa, 'candidate': bb, 'regressed': regressed,
                          'paired_parking_delta_seconds': statistics.mean(y['parking_time']-x['parking_time'] for x,y in both) if both else None},
              'recorded': {'baseline': records[0], 'candidate': records[winner]},
              'training_ranking': [{'profile_id': i,'profile': profiles[i],**aggregate([cached[i,c['id']] for c in train])} for i in ranking],
              'new_trial_count': len(profiles)+sum(1 for _ in (args.output/'trials.jsonl').open()),
              'elapsed_seconds': time.perf_counter()-started,'defaults_changed': False,'deployed': False}
    save(args.output/'result.json',result)
    save(args.output/'candidate-config.json',profiles[winner])
    print(json.dumps(result,indent=2),flush=True)


if __name__ == '__main__':
    main()
