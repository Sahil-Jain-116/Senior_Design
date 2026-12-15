"""Run repeatable headless trials; never change controller gains between seeds."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from model import Config
from simulation import Simulation


def evaluate(seeds,scenarios,seconds):
    rows=[]
    for scenario in scenarios:
        for seed in seeds:
            sim=Simulation(Config(scenario=scenario,seed=seed))
            sim.step(round(seconds/sim.dt))
            row={'scenario':scenario,'seed':seed,'state':sim.control.state,'collision':sim.collision,
                 **sim.metrics,'accepted':sim.filter.accepted,'rejected':sim.filter.rejected,'tof_updates':sim.filter.tof_updates}
            rows.append(row)
            print(f"{scenario:12} seed={seed:3} pass={sim.park_pass} position={sim.metrics['position_error']*100:.2f}cm yaw={sim.metrics['heading_error']:.2f}deg",flush=True)
    return {'schema':1,'seconds':seconds,'base_config':asdict(Config()),'trials':rows,
            'parking_passes':sum(r['parking_pass'] for r in rows),'collisions':sum(r['collision'] for r in rows)}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--seeds',type=int,nargs='+',default=[55,56,57])
    p.add_argument('--scenarios',nargs='+',default=['straight','arc','s_curve','occlusion'])
    p.add_argument('--seconds',type=float,default=48)
    p.add_argument('--output',default='evaluation.json')
    args=p.parse_args()
    result=evaluate(args.seeds,args.scenarios,args.seconds)
    Path(args.output).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(f"Parking: {result['parking_passes']}/{len(result['trials'])}; collisions: {result['collisions']}")
