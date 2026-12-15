"""Run a fixed case manifest in parallel, without parameter selection."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import time
from optimize import BASELINE, aggregate, save, source_hash, trial


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cases', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--workers', type=int, default=6)
    args = p.parse_args()
    cases = json.loads(args.cases.read_text())
    started = time.perf_counter()
    rows = []
    hashes = source_hash()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(trial, case, BASELINE) for case in cases]
        for n, job in enumerate(as_completed(jobs), 1):
            rows.append(job.result())
            if n % 12 == 0 or n == len(jobs):
                print(f'{n}/{len(jobs)} elapsed={time.perf_counter()-started:.1f}s', flush=True)
    result = {'source_sha256': hashes, 'summary': aggregate(rows),
              'rows': sorted(rows, key=lambda r:r['case']),
              'elapsed_seconds': time.perf_counter()-started}
    save(args.output, result)
    print(json.dumps(result['summary'], indent=2), flush=True)


if __name__ == '__main__':
    main()
