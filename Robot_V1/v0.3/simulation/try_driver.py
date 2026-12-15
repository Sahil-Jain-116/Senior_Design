"""Optional compatibility probe; download the original TI model separately.

Usage: python try_driver.py PATH_TO_DRV8874_TRANS.lib
No model edits or claim of motor validation. Test load is 4 ohms plus 1 mH.
"""
import sys
from pathlib import Path
import subprocess
if '--worker' not in sys.argv:
    status = Path(__file__).parent / 'results' / 'driver_compatibility_status.txt'
    try:
        subprocess.run([sys.executable, __file__, *sys.argv[1:], '--worker'], check=True, timeout=30)
    except subprocess.TimeoutExpired:
        status.write_text('NOT VALIDATED: with XSPICE libraries loaded, the TI model probe did not complete within the 30-second execution budget. No valid transient result is claimed.\n')
    sys.exit(0)
sys.argv.remove('--worker')
model = Path(sys.argv.pop(1)).resolve()
import run as sim
sim.lib.ngSpice_Command(b'set ngbehavior=ps')
try:
    data = sim.run('driver_compatibility', [f'.include "{model.as_posix()}"',
        'Vvm vm 0 6', 'Vref ref 0 1.65',
        'Ven en 0 PULSE(0 3.3 2m 1u 1u 20m 40m)',
        'Vsleep sleep 0 PULSE(0 3.3 1m 1u 1u 20m 40m)',
        'Vdir dir 0 0', 'Vlogic logic 0 3.3',
        'Rfault logic fault 10k', 'Rsense sense 0 2490',
        'Ccp cph cpl 22n', 'Cvcp vcp vm 100n',
        'Xdriver cph cpl en 0 0 sense fault sleep out1 out2 0 0 dir 0 vcp vm ref DRV8874_TRANS',
        'Rload out1 mid 4', 'Lload mid out2 1m'],
        ['time','v(out1)','v(out2)','v(sense)','i(lload)'], '.tran 1u 5m 0 1u')
    outcome = 'Completed compatibility probe; waveform interpretation and actual motor parameters remain pending.'
except Exception as exc:
    outcome = 'NOT VALIDATED: vendor model compatibility probe failed.\n' + str(exc)
(sim.OUT / 'driver_compatibility_status.txt').write_text(outcome+'\n'+'\n'.join(sim.messages), encoding='utf-8')
print(outcome[:1500])
