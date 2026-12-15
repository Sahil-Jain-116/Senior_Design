"""Reset timing and low-voltage sequence bounds; analytical behavioral timing only."""
from pathlib import Path
import json,csv,itertools
R=Path(__file__).resolve().parents[1]/'v0.4/review/preflight';out=[]
for ramp,vt,hys,td in itertools.product([.0001,.001,.01,.1],[3.08*.98,3.08,3.08*1.02],[.009,.015],[.130,.200,.270]):
 rising=vt*(1+hys);cross=ramp*rising/3.2
 out.append(dict(ramp_to_3p2_s=ramp,falling_threshold_V=vt,rising_threshold_V=rising,delay_s=td,release_time_s=cross+td,undefined_AND_0p7_to_1p65_duration_us=ramp*(1.65-.7)/3.2*1e6,scope='Monotonic linear ramp then stable 3.2V; no ripple/glitch model; low-voltage AND output not assigned a state'))
with (R/'Reset_Ramp_Bounds.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
# A long dip below the worst falling threshold triggers reset in the bounded timing model.
# Short dips remain indeterminate; datasheet 10us immunity is typical at a specified overdrive.
dips=[]
for rail,drop,duration in itertools.product([3.2,3.3],[.025,.05,.1,.2,.4],[5e-6,50e-6,.001,.01]):
 low=rail-drop;fall=3.08*1.02
 status='NO_THRESHOLD_CROSSING' if low>=fall else 'BENCH_REQUIRED_SHORT_DIP' if duration<=50e-6 else 'BEHAVIORAL_RESET_EXPECTED_VERIFY_OVERDRIVE'
 dips.append(dict(rail_V=rail,dip_V=drop,duration_us=duration*1e6,min_V=low,result=status))
with (R/'Reset_Dip_Screen.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(dips[0]));w.writeheader();w.writerows(dips)
(R/'Reset_Sequence_Summary.json').write_text(json.dumps({'ramp_cases':len(out),'dip_cases':len(dips),'scope':'Analytical supervisor timing and threshold sweep; no transistor model or undocumented below-minimum supply behavior.','important':'11.276mV is the worst rising/release margin at 3.2V. Falling margin is 58.4mV before ripple/trace/load droop. Manual RESET shorts output, not MR: no new guaranteed 200ms delay after release.','low_rail':'SN74LVC1G08 valid operating supply starts at 1.65V. Do not claim defined gate behavior throughout ramp. PWM pulldowns remain a second relevant constraint; observe enable and both PWM outputs together.','source':'https://www.ti.com/lit/ds/symlink/tlv803e.pdf'},indent=2)+'\n')
print(len(out),'ramps;',len(dips),'dip cases')
