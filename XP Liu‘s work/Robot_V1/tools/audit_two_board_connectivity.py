"""Cross-check fresh schematic nets, physical pads and both UWB harnesses."""
from pathlib import Path
from collections import Counter
import csv, json, hashlib, math, zipfile, xml.etree.ElementTree as ET
import pcbnew as p
R=Path(__file__).resolve().parents[1]; O=R/'verification_2026-10-29'
errors=[]; results={}; boards={}; maps={}; comps={}
def need(ok,msg):
    if not ok:errors.append(msg)
def clean(net):
    net=net.lstrip('/')
    return '' if net.startswith('unconnected-') else net
for name,stem in [('main','Robot_V1'),('carrier','UWB_Carrier')]:
    d=O/name; xml=ET.parse(d/'review/Netlist.xml')
    nodes={(n.get('ref'),n.get('pin')):clean(net.get('name')) for net in xml.findall('./nets/net') for n in net.findall('node')}
    cs={c.get('ref'):c for c in xml.findall('./components/comp') if not c.get('ref').startswith('#')}
    b=p.LoadBoard(str(d/(stem+'.kicad_pcb'))); boards[name]=b;comps[name]=cs
    fps={f.GetReference():f for f in b.GetFootprints()}; pads={};total=0
    for ref,fp in fps.items():
        if ref in cs:
            need(fp.GetValue()==cs[ref].findtext('value'),f'{name}/{ref}: value mismatch')
            need(fp.IsDNP()==any(q.get('name')=='dnp' for q in cs[ref].findall('property')),f'{name}/{ref}: DNP mismatch')
        for pad in fp.Pads():
            if not pad.GetNumber():continue
            key=(ref,pad.GetNumber());total+=1
            pads[key]=clean(pad.GetNetname())
            need(pads[key]==nodes.get(key,''),f'{name}/{key}: schematic/physical pad mismatch')
    for key,net in nodes.items():
        if not key[0].startswith('#'):need(key in pads,f'{name}/{key}: missing physical pad')
    for row in csv.DictReader((d/'Connections.csv').open(encoding='utf-8-sig')):
        if row['Reference'].startswith('#'):continue
        key=(row['Reference'],row['Pin'])
        need(nodes.get(key)==clean(row['Net']),f'{name}/{key}: connection table mismatch')
    maps[name]=pads
    drc=json.loads((d/'review/DRC.json').read_text());erc=json.loads((d/'review/ERC.json').read_text())
    need(not any(drc[k] for k in ['violations','unconnected_items','schematic_parity']),name+' native DRC/parity')
    need(not any(s['violations'] for s in erc['sheets']),name+' ERC')
    results[name]={'physical_pads_checked':total,'schematic_components':len(cs),'unique_physical_pin_numbers':len(pads),'ERC':0,'DRC':0,'unconnected':0,'net_parity':0,'ERC_ignored_categories':[x['key'] for x in erc['ignored_checks']]}

main=maps['main'];carrier=maps['carrier']; checks=[]
def checkpin(board,ref,pin,expected):
    okay=maps[board].get((ref,str(pin)))==expected
    need(okay,f'{board}/{ref}.{pin} expected {expected}')
    checks.append({'board':board,'reference':ref,'pin':str(pin),'expected':expected,'pass':okay})
for pin,net in {1:'V_MODULE',2:'V_MODULE',7:'GND',8:'GND',16:'GND',15:'HOST_TX_MODULE_RX',14:'HOST_RX_MODULE_TX',11:'RESET_WAKE',9:'RUN_LED',5:'SWCLK',6:'SWDIO',3:'',4:'',10:'',12:'',13:''}.items():checkpin('carrier','U1',pin,net)
for ref in ['C3','C4']:
    checkpin('carrier',ref,1,'V_MODULE');checkpin('carrier',ref,2,'GND')
for idx,supply in [(1,'V_MODULE'),(2,'RUN_LED')]:
    checkpin('carrier','R'+str(idx),1,supply)
    need(carrier[('R'+str(idx),'2')]==carrier[('D'+str(idx),'2')],f'LED {idx} resistor/anode')
    checkpin('carrier','D'+str(idx),1,'GND')
checkpin('carrier','SW1',1,'RESET_WAKE');checkpin('carrier','SW1',2,'GND')
for ref,pin,net in [('JP4',1,'+3V3'),('JP4',2,'UWB_VCC'),('J24',1,'+5V_SYS'),('J24',2,'GND'),('J24',3,'UWB_VCC')]:checkpin('main',ref,pin,net)
need({k for k,v in main.items() if v=='UWB_VCC'}=={('JP4','2'),('J24','3'),('J14','1'),('J15','1')},'UWB supply has unexpected tie')
# Pin number to pin number harnesses; physical cable polarity remains a bench check.
interface=[]
for header,prefix,q,gate in [('J14','UWB_A','Q1','UWB_RST_A_CTL'),('J15','UWB_B','Q2','UWB_RST_B_CTL')]:
    mn=['UWB_VCC','GND',prefix+'_TX',prefix+'_RX',prefix+'_RESET_N','']
    cn=['V_MODULE','GND','HOST_TX_MODULE_RX','HOST_RX_MODULE_TX','RESET_WAKE','']
    for pin,(a,b) in enumerate(zip(mn,cn),1):
        checkpin('main',header,pin,a);checkpin('carrier','J1',pin,b)
        interface.append({'main_header':header,'main_pin':pin,'main_net':a or 'NC','carrier_pin':pin,'carrier_net':b or 'NC'})
    for pin,net in [(1,gate),(2,'GND'),(3,prefix+'_RESET_N')]:checkpin('main',q,pin,net)
    for suffix in ['TX','RX']:
        need(any(r=='U9' and n==prefix+'_'+suffix for (r,pi),n in main.items()),header+' UART does not reach MCU')
for row in csv.DictReader((O/'main/GPIO.csv').open(encoding='utf-8-sig')):
    if 'Unused'==row['Direction'] or row['Signal'] in ['BOOT','RESERVED_STRAP']:continue
    net=row['Signal'];gp={'19':'USB_D-','20':'USB_D+','43':'TXD0','44':'RXD0'}.get(row['GPIO'],'IO'+row['GPIO'])
    lib=ET.parse(O/'main/review/Netlist.xml')
    found=[n for n in lib.findall('./nets/net') for v in n.findall('node') if v.get('ref')=='U9' and v.get('pinfunction','').rsplit('_',1)[0]==gp and clean(n.get('name'))==net]
    need(bool(found),f'GPIO{row["GPIO"]} / {net} mapping differs')
# Manufacturer pin-table constraints, separate from the generated connection CSV.
for ref,side in [('U2','L'),('U3','R')]:
    for pin,net in {1:f'MOTOR_{side}_PWM',2:f'MOTOR_{side}_DIR',3:'MOTOR_ENABLE',4:f'FAULT_{side}_N',5:'+3V3',6:f'CURRENT_{side}',7:'GND',8:f'MOTOR_{side}_OUT1',9:'GND',10:f'MOTOR_{side}_OUT2',11:'VMOTOR_6V',12:f'CP_{side}_VCP',13:f'CP_{side}_H',14:f'CP_{side}_L',15:'GND',16:'GND',17:'GND'}.items():checkpin('main',ref,pin,net)
for ref,ps in {'U12':{1:'GND',2:'RESET_OK',3:'+3V3'},'U18':{1:'RUN_REQUEST',2:'RESET_OK',3:'GND',4:'MOTOR_ENABLE',5:'+3V3'},'D1':{1:'BAT_FUSED',2:'BAT_FUSED',3:'BAT_PROTECTED'},'PS1':{1:'BAT_SW',2:'GND',3:'+3V3',4:'GND'},'PS2':{1:'BAT_SW',2:'GND',3:'+5V_SYS',4:'GND'},'U5':{1:'GND',2:'ENC_L_A_5V',3:'ENC_L_A',4:'GND',5:'ENC_L_B_5V',6:'ENC_L_B',7:'GND',8:'ENC_R_A',9:'ENC_R_A_5V',10:'GND',11:'ENC_R_B',12:'ENC_R_B_5V',13:'GND',14:'+3V3'}}.items():
    for pin,net in ps.items():checkpin('main',ref,pin,net)
for ref,ps,value in [('C5',['CP_L_H','CP_L_L'],'22n'),('C10',['CP_R_H','CP_R_L'],'22n'),('C6',['CP_L_VCP','VMOTOR_6V'],'100n'),('C11',['CP_R_VCP','VMOTOR_6V'],'100n')]:
    for pin,net in enumerate(ps,1):checkpin('main',ref,pin,net)
    need(comps['main'][ref].findtext('value').split()[0]==value,'Charge pump capacitor value '+ref)
release=json.loads((R/'v0.4/review/Release_Manifest.json').read_text())['sha256']
for f in (O/'main').iterdir():
    if f.is_file() and f.suffix in ['.kicad_pcb','.kicad_sch','.kicad_sym']:
        need(f.name in release and hashlib.sha256(f.read_bytes()).hexdigest()==release.get(f.name),'Main CAD differs from manufacturing release: '+f.name)
with (O/'Interboard_Pin_Map.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=interface[0].keys());w.writeheader();w.writerows(interface)
# Classify newly exposed warning categories; quantify the five via offsets.
strict={}
for name in ['main','carrier']:
    d=json.loads((O/(name+'_strict')/'review/DRC.json').read_text())
    need(all(v['type']=='footprint_filters_mismatch' for v in d['schematic_parity']),name+' unexpected strict parity warning')
    offsets=[];items={x.m_Uuid.AsString():x for x in boards[name].GetTracks()}
    for v in d['violations']:
        need(v['type']=='track_not_centered_on_via',name+' unexpected strict DRC warning')
        if v['type']!='track_not_centered_on_via':continue
        a,b=[items[x['uuid']] for x in v['items']]
        t,via=(b,a) if isinstance(a,p.PCB_VIA) else (a,b)
        distance=min(math.hypot(pt.x-via.GetPosition().x,pt.y-via.GetPosition().y)/1e6 for pt in [t.GetStart(),t.GetEnd()])
        need(distance<.001,'Via endpoint discrepancy exceeds 1 micron')
        offsets.append({'net':via.GetNetname(),'endpoint_offset_mm':distance,'via_diameter_mm':p.ToMM(via.GetWidth(p.F_Cu)),'track_width_mm':p.ToMM(t.GetWidth())})
    strict[name]={'footprint_name_filter_warnings':len(d['schematic_parity']),'via_endpoint_offsets':offsets,'unconnected':len(d['unconnected_items']),'explanation':'Local-library names fail generic symbol filters; actual pin net mapping checked separately. Sub-micron via offsets remain well within copper.'}
# Manufacturing archive contents must match current released individual files.
archive_results=[]
for zp,folder in [(R/'v0.4/Team55_v0.4_PROTO2_Gerbers.zip',R/'v0.4/manufacturing_PROTO2'),(R/'UWB_Carrier_2up_Fabrication.zip',R/'UWB_Carrier/panel_2up/fabrication')]:
    checked=0
    with zipfile.ZipFile(zp) as z:
        need(z.testzip() is None,'Invalid ZIP '+zp.name)
        for name in z.namelist():
            if name.endswith('/'):continue
            local=folder/Path(name).name
            need(local.exists(),'Missing export '+str(local))
            if local.exists():need(z.read(name)==local.read_bytes(),'Stale archive export '+name)
            checked+=1
    archive_results.append({'archive':zp.name,'files_compared':checked})
for name,sha in json.loads((O/'Input_Hashes.json').read_text()).items():need(hashlib.sha256((R/name).read_bytes()).hexdigest()==sha,'Source changed '+name)
report={'status':'FAIL' if errors else 'PASS within stated scope','errors':errors,'boards':results,'critical_pin_checks':len(checks),'critical_pins':checks,'strict_rules':strict,'archives':archive_results,'limits':['Correct net names alone cannot validate wrong upstream specifications; manual UWB map and GPIO table are separate constraints.','Cable must connect equal pin numbers; no physical cable was tested.','No RF, thermal, real converter or whole-system simulation is implied.']}
(O/'Connectivity_Audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='critical_pins'},indent=2))
raise SystemExit(bool(errors))
