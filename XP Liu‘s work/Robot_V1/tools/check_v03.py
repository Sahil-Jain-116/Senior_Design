"""Validate the KiCad-exported v0.3 netlist, not the generator's internal model."""
from pathlib import Path
import collections, csv, json, re, xml.etree.ElementTree as ET
from build_schematic import psex, children, one

ROOT=Path(__file__).resolve().parents[1]/'v0.3'
report=ROOT/'review'
xml=ET.parse(report/'Netlist.xml')
actual={(n.get('ref'),n.get('pin')):net.get('name') for net in xml.findall('./nets/net') for n in net.findall('node')}
expected={(r['Reference'],r['Pin']):r['Net'] for r in csv.DictReader((ROOT/'Connections.csv').open(encoding='utf-8-sig')) if not r['Reference'].startswith('#')}
errors=[]
for key,net in expected.items():
    if actual.get(key)!=net:errors.append(f'Connection mismatch {key}: expected {net}, got {actual.get(key)}')
for key,net in actual.items():
    if not net.startswith('unconnected-') and key not in expected:errors.append(f'Unexpected connected pin: {key} -> {net}')

# Independently specified checks for the migration's dangerous failure modes.
critical={
 'U9':{2:'+3V3_MCU',3:'RESET_OK',4:'VBAT_SENSE',5:'CURRENT_L_ADC',6:'CURRENT_R_ADC',13:'USB_DM_MCU',14:'USB_DP_MCU',28:'VBUS_PRESENT_N',30:'WATCHDOG_HEARTBEAT',39:'RUN_REQUEST',38:'ARM_PULSE',18:'UWB_A_TX',19:'UWB_A_RX',20:'UWB_B_TX',21:'UWB_B_RX'},
 'U10':{1:'+3V3_MCU',2:'WDT_CWD',3:'+3V3_MCU',4:'GND',5:'+3V3_MCU',6:'WATCHDOG_HEARTBEAT',7:'WDO_N',9:'GND'},
 'U11':{1:'RUN_AFTER_NC_LOOP',2:'GND',3:'WDO_N',4:'SAFE_CLEAR_N',5:'+3V3_MCU',6:'RESET_OK'},
 'U12':{1:'GND',2:'RESET_OK',3:'+3V3_MCU'},
 'U4':{1:'ARM_PULSE',2:'+3V3_MCU',4:'GND',5:'MOTOR_ENABLE',6:'SAFE_CLEAR_N',7:'+3V3_MCU',8:'+3V3_MCU'},
 'U2':{1:'MOTOR_L_PWM',2:'MOTOR_L_DIR',3:'MOTOR_ENABLE',4:'FAULT_L_N',5:'VREF_LIMIT',6:'CURRENT_L',7:'GND',9:'GND',11:'VMOTOR_6V',16:'GND',17:'GND'},
 'U3':{1:'MOTOR_R_PWM',2:'MOTOR_R_DIR',3:'MOTOR_ENABLE',4:'FAULT_R_N',5:'VREF_LIMIT',6:'CURRENT_R',7:'GND',9:'GND',11:'VMOTOR_6V',16:'GND',17:'GND'},
 'J11':{1:'RUN_REQUEST',2:'RUN_AFTER_NC_LOOP'},
 'R9':{1:'RUN_AFTER_NC_LOOP',2:'GND'},
 'R10':{1:'MOTOR_ENABLE',2:'GND'},
 'U5':{1:'GND',2:'ENC_L_A_5V',3:'ENC_L_A',4:'GND',5:'ENC_L_B_5V',6:'ENC_L_B',7:'GND',8:'ENC_R_A',9:'ENC_R_A_5V',10:'GND',11:'ENC_R_B',12:'ENC_R_B_5V',13:'GND',14:'+3V3_MCU'},
 'D2':{1:'GND',2:'+3V3_MCU',3:'CURRENT_L_ADC'},
 'D3':{1:'GND',2:'+3V3_MCU',3:'CURRENT_R_ADC'},
 'Q5':{1:'VBUS_GATE',2:'GND',3:'VBUS_PRESENT_N'},
 'U13':{1:'USB_DM_PORT',2:'USB_DP_PORT',3:'GND'},
 'J19':{1:'BAT_SW',2:'GND',3:'+3V3_MCU',4:'GND'},
 'J14':{1:'+3V3_PER',2:'GND',3:'UWB_A_TX_PORT',4:'UWB_A_RX_PORT',5:'UWB_A_RESET_N'},
 'J15':{1:'+3V3_PER',2:'GND',3:'UWB_B_TX_PORT',4:'UWB_B_RX_PORT',5:'UWB_B_RESET_N'},
 'J17':{2:'+3V3_PER',3:'GND',4:'I2C_SCL_PORT',5:'I2C_SDA_PORT',6:'TOF_A_XSHUT'},
 'J18':{2:'+3V3_PER',3:'GND',4:'I2C_SCL_PORT',5:'I2C_SDA_PORT',6:'TOF_B_XSHUT'},
 'U14':{1:'RESET_OK',2:'VBAT_RAW',3:'VBAT_SENSE',4:'RESET_OK',5:'CURRENT_L_FILTER',6:'CURRENT_L_ADC',7:'GND',8:'CURRENT_R_ADC',9:'CURRENT_R_FILTER',10:'RESET_OK',11:'GND',12:'GND',13:'GND',14:'+3V3_MCU'},
 'U15':{1:'IO_READY',2:'UWB_A_TX',3:'UWB_A_TX_PORT',4:'IO_READY',5:'UWB_A_RX',6:'UWB_A_RX_PORT',7:'GND',8:'UWB_B_TX_PORT',9:'UWB_B_TX',10:'IO_READY',11:'UWB_B_RX_PORT',12:'UWB_B_RX',13:'IO_READY',14:'+3V3_PER'},
 'U16':{1:'IO_READY',2:'I2C_SDA',3:'I2C_SDA_PORT',4:'IO_READY',5:'I2C_SCL',6:'I2C_SCL_PORT',7:'GND',8:'DEBUG_TX_PORT',9:'UART0_TX_DEBUG_OR_CAM',10:'IO_READY',11:'DEBUG_RX_PORT',12:'UART0_RX_DEBUG_OR_CAM',13:'IO_READY',14:'+3V3_PER'},
 'U17':{1:'GND',2:'PER_RESET_N',3:'+3V3_PER'},
 'U18':{1:'RESET_OK',2:'PER_RESET_N',3:'GND',4:'IO_READY',5:'+3V3_MCU'},
 'R18':{1:'+3V3_MCU',2:'TOF_A_SHUT_CTL'},
 'R19':{1:'+3V3_MCU',2:'TOF_B_SHUT_CTL'},
 'C25':{1:'CURRENT_L_FILTER',2:'GND'},
 'C26':{1:'CURRENT_R_FILTER',2:'GND'},
 'J22':{1:'+5V_CAM',2:'GND',3:'CAM_A_RX',4:'CAM_A_TX'},
 'J23':{1:'+5V_CAM_B',2:'GND',3:'CAM_B_RX',4:'CAM_B_TX'},
 'JP1':{1:'+5V_SYS',2:'+5V_CAM'},
 'JP2':{1:'+5V_SYS',2:'+5V_CAM_B'},
 'JP3':{1:'CAM_A_RX',2:'CAM_A_TX',3:'CAM_TX_SELECT',4:'CAM_RX_SELECT',5:'CAM_B_RX',6:'CAM_B_TX'},
 'R44':{1:'DEBUG_TX_PORT',2:'CAM_TX_SELECT'},
 'R45':{1:'DEBUG_RX_PORT',2:'CAM_RX_SELECT'},
 'C40':{1:'+5V_CAM_B',2:'GND'},
}
for ref,pins in critical.items():
    for pin,net in pins.items():
        if actual.get((ref,str(pin)))!=net:errors.append(f'Critical net mismatch: {ref}.{pin} != {net}')
components={c.get('ref'):c for c in xml.findall('./components/comp')}
for removed in ['U6','U7','U8','Y1','J5','J6','J7','J16','F1']:
    if removed in components:errors.append(f'Superseded part still present: {removed}')
if components['U9'].findtext('value')!='ESP32-S3-WROOM-1-N16':errors.append('Incorrect ESP module variant')
vbus={(r,p) for (r,p),n in actual.items() if n=='USB_VBUS'}
if vbus!={('J21',p) for p in ['A4','A9','B4','B9']}|{('R35','1')}:
    errors.append(f'VBUS isolation failed: {vbus}')
for ref,pins in {'U9':[15,16,26,29],'J14':[6],'J15':[6],'J17':[1,7],'J18':[1,7],'J22':[5],'J23':[5],'U10':[8],'U4':[3],'J21':['A8','B8']}.items():
    for pin in pins:
        if not actual.get((ref,str(pin)),'unconnected-').startswith('unconnected-'):errors.append(f'Expected NC pin driven: {ref}.{pin}')
for ref in ['R11','R12','R13','R14','R44','R45']:
    properties={p.get('name'):p.get('value') for p in components[ref].findall('property')}
    if 'dnp' not in properties:errors.append(f'Expected DNP: {ref}')

# Check every schematic pin, including intentional NCs, has a physical pad.
lib_root=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
pad_checks=0
libparts={(p.get('lib'),p.get('part')):p for p in xml.findall('./libparts/libpart')}
for ref,comp in components.items():
    lib,footprint=comp.findtext('footprint').split(':',1)
    path=(ROOT/'Robot_V1.pretty' if lib=='Robot_V1' else lib_root/(lib+'.pretty'))/(footprint+'.kicad_mod')
    if not path.exists():errors.append(f'Missing footprint: {ref} {path}');continue
    pads={p[1] for p in children(psex(path.read_text(encoding='utf-8')),'pad') if p[1]}
    src=comp.find('libsource');part=libparts[(src.get('lib'),src.get('part'))]
    pins={p.get('num') for p in part.findall('./pins/pin')}
    if pins-pads:errors.append(f'Missing physical pads: {ref} {pins-pads}')
    pad_checks+=1
erc=json.loads((report/'ERC.json').read_text())
violations=[v for s in erc['sheets'] for v in s['violations']]
if violations:errors.append(f'ERC reports {len(violations)} violations')
lines=[
    'Robot V1 v0.3 verification - 2026-10-08',
    f'KiCad {erc["kicad_version"]}; exported netlist and ERC report checked.',
    f'Connected physical pins compared with Connections.csv: {len(expected)}; mismatches: '+str(sum(actual.get(k)!=v for k,v in expected.items())),
    f'Independent critical pin assertions: {sum(map(len,critical.values()))}.',
    f'Component footprints checked for all schematic pin numbers: {pad_checks}.',
    f'ERC violations: {len(violations)}; no individual exclusions added.',
    'KiCad ignored check categories: '+', '.join(i['key'] for i in erc['ignored_checks'])+'.',
    'USB VBUS direct-net isolation, N16 variant, removed circuitry, NC straps and DNP options checked.',
    'Pin/pad existence is not a dimensional, polarity, thermal, assembly or hardware validation.',
    'Motor-only power / rail sequencing / ADC injection, power transients, sensor load and stopping time require bench tests.',
    'RESULT: '+('FAIL' if errors else 'PASS'),
]+errors
(report/'Verification.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('\n'.join(lines))
raise SystemExit(bool(errors))
