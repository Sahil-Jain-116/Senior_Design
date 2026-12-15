"""Check the actual KiCad-exported electrical graph, not just drawing coordinates."""
from pathlib import Path
import csv,json
from build_schematic import psex,children,one,ROOT
r=psex((ROOT/'review/Robot_V1.net').read_text(encoding='utf-8'))
actual={}; netnodes={}
for net in children(one(r,'nets'),'net'):
    name=one(net,'name')[1]; ns=[]
    for node in children(net,'node'):
        key=(one(node,'ref')[1],one(node,'pin')[1]);actual[key]=name;ns.append(key)
    netnodes[name]=ns
errors=[];checked=0
for row in csv.DictReader((ROOT/'Connections.csv').open(encoding='utf-8-sig')):
    if row['Reference'].startswith('#'):continue
    checked+=1;key=(row['Reference'],row['Pin'])
    if actual.get(key)!=row['Net']:errors.append(f'{key}: intended {row["Net"]}, actual {actual.get(key)}')
# Independently reviewed important device pin requirements.
requirements={('U2','11'):'VMOTOR_6V',('U3','11'):'VMOTOR_6V',('U2','17'):'GND',('U3','17'):'GND',('U2','3'):'MOTOR_ENABLE',('U3','3'):'MOTOR_ENABLE',('U4','5'):'MOTOR_ENABLE',('U4','6'):'SAFE_CLEAR_N',('U4','1'):'ARM_PULSE',('U6','22'):'GND',('U6','23'):'UWB_B_TX',('U6','24'):'UWB_B_RX',('U6','9'):'+3V3_PER',('U6','10'):'GND',('U6','11'):'GND',('U7','5'):'CURRENT_L_ADC',('U7','6'):'CURRENT_R_ADC'}
requirements.update({('U6','21'):'MOTOR_R_DIR',('R28','1'):'MOTOR_R_DIR',('U8','1'):'+5V_SYS',('U8','5'):'+3V3_CAM',('J16','1'):'+3V3_CAM',('J16','3'):'I2C_SCL',('J16','4'):'I2C_SDA',('J16','9'):'CAM_D7',('J16','16'):'CAM_D0',('J16','17'):'CAM_RESET_N',('J17','2'):'+3V3_PER',('J17','6'):'TOF_A_XSHUT',('J18','6'):'TOF_B_XSHUT'})
for k,v in requirements.items():
    if actual.get(k)!=v:errors.append(f'Critical pin {k}: {actual.get(k)} != {v}')
for rail in ['GND','BAT_RAW','BAT_SW','VMOTOR_6V','+5V_SYS','+5V_DEV','+3V3_PER','3V3_DEV']:
    if rail not in netnodes:errors.append('Missing separate rail: '+rail)
# Header-only unused pins must not be assigned: straps, USB, flash/PSRAM, console.
for key in [('J6',str(p)) for p in [3,13,14]]+[('J7',str(p)) for p in [2,3,10,11,12,13,14,15,16,19,20]]:
    if key in actual and not actual[key].startswith('unconnected-'):errors.append('Reserved DevKit pin connected: '+str(key))
# All explicitly selected footprints must exist in KiCad's installed libraries.
fpbase=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
pending=[]
for row in csv.DictReader((ROOT/'BOM_draft.csv').open(encoding='utf-8-sig')):
    if row['Reference'].startswith('#'):continue
    if not row['Footprint']:pending.append(row['Reference']+': footprint pending');continue
    lib,name=row['Footprint'].split(':',1)
    fpfile=(ROOT/(lib+'.pretty')/(name+'.kicad_mod')) if lib=='Robot_V1' else (fpbase/(lib+'.pretty')/(name+'.kicad_mod'))
    if not fpfile.exists():errors.append('Missing footprint: '+row['Footprint'])
out={'result':'PASS' if not errors else 'FAIL','exported_pin_net_assignments_checked':checked,'critical_pin_checks':len(requirements),'net_count':len(netnodes),'errors':errors,'pending':pending,'scope':'Connectivity only; no analog simulation, PCB DRC, mechanical fit, thermal validation or real hardware test.'}
(ROOT/'review/Connectivity_check.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2));assert not errors
