"""Independent DC/tolerance bounds from the exported v0.3 netlist.

This is arithmetic, not a transistor simulation or hardware qualification.
"""
from pathlib import Path
import itertools, json, hashlib, xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1]/'v0.3'
x=ET.parse(R/'review/Netlist.xml')
values={c.get('ref'):c.findtext('value') for c in x.findall('./components/comp')}
def ohm(ref):
    v=values[ref].split()[0]
    return float(v.rstrip('kR'))*(1000 if 'k' in v else 1)
def parallel(*rs):return 1/sum(1/r for r in rs)
def result(rb,rs,sh,bleed):
    low=parallel(sh,bleed);load=rs+low;effective=parallel(rb,load)
    return {'effective_ipropi_ohm':effective,'adc_per_driver_voltage':low/load,
            'adc_volts_per_amp':450e-6*effective*low/load,
            'initial_limit_amp':1.65/(450e-6*effective),
            'switch_input_at_3mA_V':.003*effective*low/load}
nom=result(ohm('R5'),ohm('R26'),ohm('R48'),ohm('R50'))
corners=[result(*(ohm(r)*t for r,t in zip(['R5','R26','R48','R50'],ts))) for ts in itertools.product([.99,1.01],repeat=4)]
battery=[8.4*parallel(ohm('R23')*b,ohm('R47')*c)/(ohm('R22')*a+parallel(ohm('R23')*b,ohm('R47')*c)) for a,b,c in itertools.product([.99,1.01],repeat=3)]
nb=parallel(ohm('R23'),ohm('R47'))/(ohm('R22')+parallel(ohm('R23'),ohm('R47')))
off_bat=[8.4*(ohm('R23')*b)/(ohm('R22')*a+ohm('R23')*b) for a,b in itertools.product([.99,1.01],repeat=2)]
# Off-state current path loses the 100k output load: check that corner separately.
off_current=[.003*parallel(ohm('R5')*a,ohm('R26')*b+ohm('R48')*c)*(ohm('R48')*c)/(ohm('R26')*b+ohm('R48')*c) for a,b,c in itertools.product([.99,1.01],repeat=3)]
data={'date':'2026-10-08','scope':'DC arithmetic only; NOT hardware or transient validation',
 'nominal':nom,'battery_gain_on':nb,'battery_on_at_8p4V_range': [min(battery),max(battery)],
 'battery_raw_off_at_8p4V_max':max(off_bat),
 'current_switch_input_at_3mA_on_max':max(c['switch_input_at_3mA_V'] for c in corners),
 'current_switch_input_at_3mA_off_max':max(off_current),
 'adc_output_off_at_2uA_max':2e-6*ohm('R50')*1.01,
 'sources':{'TMUX1511':'https://www.ti.com/lit/ds/symlink/tmux1511.pdf','DRV8874':'https://www.ti.com/lit/ds/symlink/drv8874.pdf'},
 'netlist_sha256':hashlib.sha256((R/'review/Netlist.xml').read_bytes()).hexdigest()}
assert max(off_bat)<3.6
assert max(off_current)<3.6
assert data['adc_output_off_at_2uA_max']<.3
data['result']='PASS for stated DC bounds only'
(R/'review/Power_Bounds.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
print(json.dumps(data,indent=2))
