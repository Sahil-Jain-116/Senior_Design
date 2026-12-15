"""Read-only CAD audit, with reports written only into v0.4/review.

Run with KiCad 10 Python after exporting the native XML netlist and ERC/DRC.
This script does not modify the schematic, PCB, libraries or historical inputs.
"""
from pathlib import Path
import csv, json, hashlib, re, math, xml.etree.ElementTree as ET
import pcbnew as k

R = Path(__file__).resolve().parents[1] / 'v0.4'
xml = ET.parse(R / 'review/Netlist.xml')
actual = {(n.get('ref'), n.get('pin')): net.get('name')
          for net in xml.findall('./nets/net') for n in net.findall('node')}
comps = {c.get('ref'): c for c in xml.findall('./components/comp')}
expected = {(r['Reference'], r['Pin']): r['Net'] for r in
            csv.DictReader((R/'Connections.csv').open(encoding='utf-8-sig'))
            if not r['Reference'].startswith('#')}
errors = []
def require(condition, message):
    if not condition: errors.append(message)
for key, net in expected.items():
    require(actual.get(key) == net, f'CSV/netlist mismatch: {key}: {net} / {actual.get(key)}')
for key, net in actual.items():
    require(net.startswith('unconnected-') or key in expected, f'Unexpected connected pin: {key}')

critical = {
    'D1':{1:'BAT_FUSED',2:'BAT_FUSED',3:'BAT_PROTECTED'},
    'JP4':{1:'+3V3',2:'UWB_VCC'}, 'J24':{1:'+5V_SYS',2:'GND',3:'UWB_VCC'},
    'J14':{1:'UWB_VCC',2:'GND',3:'UWB_A_TX',4:'UWB_A_RX',5:'UWB_A_RESET_N'},
    'J15':{1:'UWB_VCC',2:'GND',3:'UWB_B_TX',4:'UWB_B_RX',5:'UWB_B_RESET_N'},
    'U18': {1:'RUN_REQUEST',2:'RESET_OK',3:'GND',4:'MOTOR_ENABLE',5:'+3V3'},
    'U12': {1:'GND',2:'RESET_OK',3:'+3V3'},
    'R3': {1:'RUN_REQUEST',2:'GND'}, 'R10':{1:'MOTOR_ENABLE',2:'GND'},
    'U9': {2:'+3V3',3:'RESET_OK',4:'VBAT_SENSE',39:'RUN_REQUEST'},
    'U2': {3:'MOTOR_ENABLE',5:'+3V3',6:'CURRENT_L',7:'GND',9:'GND',11:'VMOTOR_6V',16:'GND',17:'GND'},
    'U3': {3:'MOTOR_ENABLE',5:'+3V3',6:'CURRENT_R',7:'GND',9:'GND',11:'VMOTOR_6V',16:'GND',17:'GND'},
    'R5':{1:'CURRENT_L',2:'GND'}, 'R7':{1:'CURRENT_R',2:'GND'},
    'R22':{1:'BAT_SW',2:'VBAT_MID'},'R65':{1:'VBAT_MID',2:'VBAT_RAW'},
    'R23':{1:'VBAT_RAW',2:'GND'},'R47':{1:'VBAT_SENSE',2:'GND'},
    'U14':{1:'RESET_OK',2:'VBAT_RAW',3:'VBAT_SENSE',4:'RESET_OK',5:'UART0_TX_DEBUG_OR_CAM',6:'DEBUG_TX_PORT',9:'UART0_RX_DEBUG_OR_CAM',8:'DEBUG_RX_PORT',10:'RESET_OK',7:'GND',14:'+3V3'},
    'U15':{14:'CAM_A_3V3_RETURN',1:'CAM_A_3V3_RETURN',4:'CAM_A_3V3_RETURN',2:'CAM_A_TX_BUS',3:'CAM_A_RX',5:'CAM_A_RX_BUS',6:'CAM_A_TX'},
    'U16':{14:'CAM_B_3V3_RETURN',1:'CAM_B_3V3_RETURN',4:'CAM_B_3V3_RETURN'},
    'J22':{1:'+5V_CAM',2:'GND',3:'CAM_A_RX',4:'CAM_A_TX',5:'CAM_A_3V3_RETURN'},
    'J23':{1:'+5V_CAM_B',2:'GND',3:'CAM_B_RX',4:'CAM_B_TX',5:'CAM_B_3V3_RETURN'},
    'PS1':{1:'BAT_SW',2:'GND',3:'+3V3',4:'GND'},
    'PS2':{1:'BAT_SW',2:'GND',3:'+5V_SYS',4:'GND'},
    'U13':{1:'USB_DM_PORT',2:'USB_DP_PORT',3:'GND'},
    'JP3':{1:'CAM_A_TX_BUS',2:'CAM_A_RX_BUS',3:'DEBUG_TX_PORT',4:'DEBUG_RX_PORT',5:'CAM_B_TX_BUS',6:'CAM_B_RX_BUS'},
}
for ref, pins in critical.items():
    for pin, net in pins.items():
        require(actual.get((ref,str(pin))) == net, f'Critical assertion: {ref}.{pin} != {net}')
for pin in [5,6,30,38]:
    require(actual.get(('U9',str(pin)), 'unconnected-').startswith('unconnected-'),f'Obsolete GPIO still used: U9.{pin}')
for ref in ['U1','U4','U10','U11','U17','J11','J4','J19','D2','D3']:
    require(ref not in comps, f'Removed function remains: {ref}')
for net in actual.values():
    require(not any(n in net for n in ['ARM_PULSE','WATCHDOG','WDO_N','CURRENT_L_ADC','CURRENT_R_ADC','SAFE_CLEAR','3V3_PER','3V3_MCU']),f'Obsolete net: {net}')
require({key for key,net in actual.items() if net=='UWB_VCC'} == {('JP4','2'),('J24','3'),('J14','1'),('J15','1')}, 'UWB rail must be separated from main 3V3 without the loose shunt')
vbus = {key for key, net in actual.items() if net=='USB_VBUS'}
require(vbus == {('J21',p) for p in ['A4','A9','B4','B9']} | {('R35','1')}, 'USB VBUS is not sense-only')

b = k.LoadBoard(str(R/'Robot_V1.kicad_pcb'))
fps = {f.GetReference():f for f in b.GetFootprints()}
require(set(fps)==set(comps)|{'H1','H2','H3','H4'}, 'PCB/schematic reference set mismatch')
pad_count=0
for ref,c in comps.items():
    require(ref in fps, f'Missing PCB reference: {ref}')
    if ref not in fps: continue
    f=fps[ref]
    require(f.GetValue()==c.findtext('value'), f'Value mismatch: {ref}')
    dnp=any(p.get('name')=='dnp' for p in c.findall('property'))
    require(f.IsDNP()==dnp, f'DNP mismatch: {ref}')
    pads={p.GetNumber() for p in f.Pads() if p.GetNumber()}
    for (rr,pin),net in actual.items():
        if rr==ref:require(pin in pads, f'Missing physical pad: {ref}.{pin}')
    for p in f.Pads():
        if not p.GetNumber(): continue
        pad_count+=1
        net=actual.get((ref,p.GetNumber()),'')
        if net.startswith('unconnected-'):net=''
        pn=p.GetNetname()
        if pn.startswith('unconnected-'):pn=''
        require(net==pn,f'PCB pad mismatch: {ref}.{p.GetNumber()}: {net} / {pn}')
require(b.GetCopperLayerCount()==4,'Not a four-layer board')
bb=b.GetBoardEdgesBoundingBox()
require(abs(k.ToMM(bb.GetWidth())-140)<.2 and abs(k.ToMM(bb.GetHeight())-120)<.2,'Board dimensions differ')
module_cfg=json.loads((R/'mechanical/pad_fit4_thin/Pad_Fit_Parameters.json').read_text())
for ref,mod in zip(['PS1','PS2'],module_cfg['modules']):
    f=fps[ref];ps={p.GetNumber():p for p in f.Pads()};angle=math.radians(f.GetOrientationDegrees())
    require(len(ps)==len(mod['pads']) and all(p.GetAttribute()==k.PAD_ATTRIB_SMD for p in f.Pads()),f'{ref}: direct-solder pads required, no locating holes')
    require(f.GetFPID().GetLibItemName()==mod['name']+'_PhotoFit_SMD',f'{ref}: wrong module footprint revision')
    for land in mod['pads']:
        p=ps[land['pin']];dx=land['x']-mod['width']/2;dy=land['y']-mod['depth']/2
        x=k.ToMM(f.GetPosition().x)+dx*math.cos(angle)+dy*math.sin(angle)
        y=k.ToMM(f.GetPosition().y)-dx*math.sin(angle)+dy*math.cos(angle)
        require(math.hypot(k.ToMM(p.GetPosition().x)-x,k.ToMM(p.GetPosition().y)-y)<.001,f'{ref}.{land["pin"]}: print/CAD pad location mismatch')
        require(abs(k.ToMM(p.GetSize().x)-land['w'])<.001 and abs(k.ToMM(p.GetSize().y)-land['h'])<.001,f'{ref}.{land["pin"]}: print/CAD land size mismatch')
        require(not p.IsOnLayer(k.F_Paste),f'{ref}: hand-solder module must omit paste')
        if not land['pin']:require(p.GetNetCode()==0,f'{ref}: mechanical fixing pad must remain electrically isolated')
require(k.ToMM(fps['J14'].GetPosition().x)<56 and k.ToMM(fps['J15'].GetPosition().x)>184,'UWB headers must be on left/right edges')
require(all(k.ToMM(fps[r].GetPosition().y)<57 for r in ['J17','J18']),'ToF headers must be on front edge')
require(not any(t.GetLayer()==k.In1_Cu and not isinstance(t,k.PCB_VIA) for t in b.GetTracks()),'Ground reference layer must have no signal routes')
for t in b.GetTracks():
    if not isinstance(t,k.PCB_VIA):continue
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute()==k.PAD_ATTRIB_SMD:
                require(not p.GetEffectiveShape(k.F_Cu).Collide(k.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2),k.FromMM(.1)),f'Via drill too close to SMD pad {f.GetReference()}.{p.GetNumber()}')
for name,h in json.loads((R/'review/Design_Input_Hashes.json').read_text()).items():
    require(hashlib.sha256((R.parent/'v0.3'/name).read_bytes()).hexdigest()==h,f'Historical v0.3 modified: {name}')
erc=json.loads((R/'review/ERC.json').read_text());drc=json.loads((R/'review/DRC.json').read_text())
require(not any(s['violations'] for s in erc['sheets']),'ERC violations')
for field in ['violations','unconnected_items','schematic_parity']:
    require(not drc.get(field),f'DRC {field}')
inventory=list(csv.DictReader((R/'Inventory_Reconciliation.csv').open(encoding='utf-8-sig')))
for row in inventory:
    require(int(row['Used_default_three'])<=int(row['Paid_available']),f'Paid stock exceeded: {row["MPN"]}')
result={'result':'FAIL' if errors else 'PASS','errors':errors,
        'connected_pin_checks':len(expected),'physical_pads_checked':pad_count,
        'critical_pin_assertions':sum(map(len,critical.values())),
        'schematic_components':len(comps),'pcb_footprints':len(fps),
        'paid_inventory_rows_checked':len(inventory),
        'mechanical_pad_coordinates_checked':9,
        'mechanical_fit_status':'User confirmed module dimensions and PCB pad/voltage mapping; PAD-FIT4 corrects mirrored STL coordinates only; no powered qualification',
        'erc_ignored_categories':[v['key'] for v in erc['ignored_checks']],
        'drc_ignored_categories':[v['key'] for v in drc['ignored_checks']],
        'scope':'CAD consistency and explicit connection assertions; no physical or thermal validation'}
(R/'review/Independent_Checks.json').write_text(json.dumps(result,indent=2)+'\n')
positions=[{'Reference':ref,'X_mm':k.ToMM(f.GetPosition().x),'Y_mm':k.ToMM(f.GetPosition().y),'Rotation_deg':f.GetOrientationDegrees(),'DNP':f.IsDNP()} for ref,f in sorted(fps.items())]
(R/'review/Placement.json').write_text(json.dumps(positions,indent=2)+'\n')
print(json.dumps(result,indent=2))
raise SystemExit(bool(errors))
