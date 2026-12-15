"""Create the initial UWB carrier discussion schematic, never manufacturing files.

Unresolved electrical and mechanical choices deliberately have no footprints.
Existing main-board files are read-only. Refuse to overwrite a manually edited draft.
"""
from pathlib import Path
import sys, json, uuid, csv, hashlib, copy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'tools'))
# This module's build() is protected by its __main__ guard.
from build_schematic import sym, psex, sx, one, children, q, Atom

NAME = 'UWB_Carrier'
NS = uuid.UUID('cd044eb6-c319-4aaa-b4e2-e62366414140')
def uid(key): return str(uuid.uuid5(NS, key))
RID = uid('root')
nodes, libs, assignments, components = [], {}, [], []
serial = 0
def ident():
    global serial
    serial += 1
    return uid('item-' + str(serial))
def text(s, x, y, size=1.4):
    nodes.append(f'(text {q(s)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{ident()}"))')
def wire(a, b):
    nodes.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{ident()}"))')
def label(n, x, y, angle=0):
    nodes.append(f'(label {q(n)} (at {x} {y} {angle}) (effects (font (size 1.1 1.1)) (justify {"right" if angle == 180 else "left"} bottom)) (uuid "{ident()}"))')
def custom(name, pin_defs, half_width=22.86):
    counts = {side: sum(p[3] == side for p in pin_defs) for side in ('L','R')}
    h = max(counts.values()) * 2.54 + 2.54
    body = f'(symbol "UWB_Carrier:{name}" (pin_names (offset 0.6)) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 {h+5.08} 0) (effects (font (size 1.27 1.27)))) (property "Value" {q(name)} (at 0 {h+2.54} 0) (effects (font (size 1.27 1.27)))) (symbol "{name}_0_1" (rectangle (start {-half_width} {h}) (end {half_width} {-h}) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol "{name}_1_1"'
    ix = {'L':0,'R':0}
    for num, pn, typ, side in pin_defs:
        y = (counts[side]-1)*2.54-ix[side]*5.08
        ix[side] += 1
        x = (-1 if side == 'L' else 1)*(half_width+5.08)
        body += f'(pin {typ} line (at {x} {y} {0 if side == "L" else 180}) (length 5.08) (name {q(pn)} (effects (font (size 1 1)))) (number {q(num)} (effects (font (size 1 1)))))'
    libs['UWB_Carrier:'+name] = psex(body+'))')
def place(lib, ref, value, x, y, nets, footprint='', dnp=False, rotate=0):
    a = libs.get(lib)
    if a is None:
        a = copy.deepcopy(sym(lib)); libs[lib] = a
    pins = [p for sub in children(a,'symbol') for p in children(sub,'pin')]
    import math
    c, s = round(math.cos(math.radians(rotate))), round(math.sin(math.radians(rotate)))
    pos = {}
    for p in pins:
        at = one(p,'at'); px, py = float(at[1]), float(at[2])
        pos[str(one(p,'number')[1])] = (round(x+c*px-s*py,4), round(y-s*px-c*py,4), (int(at[3])+rotate)%360)
    passive = lib.startswith('Device:') and len(pins)==2
    top = min(v[1] for v in pos.values())
    tx, ty = (x+5.08,y-1.27) if passive else (x,top-8.89)
    justify = '(justify left)' if passive else ''
    inst = f'(symbol (lib_id {q(lib)}) (at {x} {y} {rotate}) (unit 1) (in_bom yes) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid "{uid(ref)}")'
    for pn,pv,xx,yy,hidden in [('Reference',ref,tx,ty,False),('Value',value,tx,ty+2.54,False),('Footprint',footprint,x,y,True)]:
        inst += f'(property {q(pn)} {q(pv)} (at {xx} {yy} {rotate if passive else 0}) (effects (font (size 1.1 1.1)) {justify if not hidden else ""} {"(hide yes)" if hidden else ""}))'
    for p in pins:
        num = str(one(p,'number')[1]); px,py,ang = pos[num]; net = nets.get(num)
        inst += f'(pin {q(num)} (uuid "{uid(ref+"-pin-"+num)}"))'
        if net is None:
            nodes.append(f'(no_connect (at {px} {py}) (uuid "{ident()}"))')
        else:
            dx,dy = {0:(-5.08,0),180:(5.08,0),90:(0,5.08),270:(0,-5.08)}[ang]
            ex,ey = round(px+dx,4),round(py+dy,4)
            wire((px,py),(ex,ey)); label(net,ex,ey,180 if dx<0 else 0)
            assignments.append([ref,num,str(one(p,'name')[1]),net])
    inst += f'(instances (project "{NAME}" (path "/{RID}" (reference {q(ref)}) (unit 1)))))'
    nodes.append(inst)
    components.append([ref,value,footprint,'OPTIONAL - may omit' if dnp else 'DRAFT',6])

custom('MAUWBM', [('1','3V3','power_in','L'),('2','3V3','power_in','L'),('15','UART1_RX','input','L'),('11','RESET_WAKE','input','L'),('7','GND','power_in','L'),('8','GND','power_in','L'),('16','GND','power_in','L'),('14','UART1_TX','output','R'),('9','RUN_LED','output','R'),('12','TX_LED','output','R'),('13','RX_LED','output','R'),('5','SWCLK','input','R'),('6','SWDIO','bidirectional','R'),('3','SDA_RESERVED','no_connect','R'),('4','SCL_RESERVED','no_connect','R'),('10','UART2_TX_RESERVED','no_connect','R')])
custom('LDO_SELECTION_PENDING',[('IN','IN','power_in','L'),('GND','GND','power_in','L'),('OUT','OUT','power_out','R')],12.7)

text('MAUWBM CARRIER / SIX IDENTICAL BOARDS',15,13,2.8)
text('Main-board 3.3 V direct; optional PWR/RUN LEDs; 2-layer carrier. User confirmed manual pin photograph is the module BACK.',15,21,1.5)
text('1  MAIN-BOARD HARNESS',15,34,1.8)
place('Connector_Generic:Conn_01x06','J1','MAIN J14 / J15',55.88,66.04,{'1':'V_MODULE','2':'GND','3':'HOST_TX_MODULE_RX','4':'HOST_RX_MODULE_TX','5':'RESET_WAKE'},footprint='UWB_Carrier:Header_1x06_MainBoard')
text('Pin 1 = MAIN 3.3 V. NEVER APPLY 5 V.\nPin 3 = main-board TX -> module RX.\nPin 4 = main-board RX <- module TX.\nPin 6 stays open. Straight 2.54 mm header approved.',15,94,1.3)

text('2  MODULE PINOUT',145,34,1.8)
place('UWB_Carrier:MAUWBM','U1','MAUWBM',203.2,81.28,{'1':'V_MODULE','2':'V_MODULE','15':'HOST_TX_MODULE_RX','11':'RESET_WAKE','7':'GND','8':'GND','16':'GND','14':'HOST_RX_MODULE_TX','9':'RUN_LED','5':'SWCLK','6':'SWDIO'},footprint='UWB_Carrier:MAUWBM_Manual_Numbering')
text('30 x 21 mm module; 2.2 mm pad pitch.\nTop assembly view: power pins 1/2 on RIGHT.\nReserved pins and TX/RX indicator outputs stay open.',145,119,1.3)

text('3  APPROVED DIRECT POWER',292,34,1.8)
text('Main-board PS1: DFR0570 buck converter.\nInput: switched battery, rated 5.5-28 V.\nOutput: 3.3 V +/-0.1 V (manufacturer rating).\nJP4: SHUNT FITTED. J24: LEAVE OPEN.\nJ14/J15 pin 1 -> carrier J1 pin 1 -> module pins 1/2.',292,52,1.4)
text('No local LDO. No 5 V input or bypass selection.\nPower, UART and ground follow the existing harness.\nC3/C4 are located close to module supply pads.',292,86,1.4)
text('Supply compatibility remains open: module manual says\nnot above 3.3 V. User chooses direct supply for prototype.\nMeasure module-pad DC, startup and motor-load transients.',292,111,1.3)

text('4  OPTIONAL INDICATORS',15,146,1.8)
for i,(name,net) in enumerate([('PWR','V_MODULE'),('RUN','RUN_LED')],1):
    xx=30.48+(i-1)*57.15
    place('Device:R','R'+str(i),'2.2k / 5%',xx,170.18,{'1':net,'2':name+'_ANODE'},footprint='UWB_Carrier:R_0805_MainBoard',dnp=True)
    place('Device:LED','D'+str(i),name+' / RED 1206',xx,191.77,{'1':'GND','2':name+'_ANODE'},footprint='UWB_Carrier:LED_1206',dnp=True,rotate=90)
text('Both LED + resistor branches may be omitted.\nPWR: supply present. RUN: module operation indicator.\nRUN: configuration ~1 s; working ~0.1 s blink intervals.\nTag sleep is an exception. RUN does not prove ranging success.\nRed 1206 / 2.2k 0805: verify brightness and output loading.',15,213,1.25)

text('5  LOCAL BYPASS / RESET',273,146,1.8)
place('Device:C','C3','100n / 50V X7R',279.4,170.18,{'1':'V_MODULE','2':'GND'},footprint='UWB_Carrier:C_1206_MainBoard')
place('Device:C_Polarized','C4','100u / P2.5-3.5 / D<=8',345.44,170.18,{'1':'V_MODULE','2':'GND'},footprint='UWB_Carrier:CP_D8_P2p5_3p5_MainBoard')
place('Switch:SW_Push','SW1','RESET / OPTIONAL',300.99,205.74,{'1':'RESET_WAKE','2':'GND'},footprint='UWB_Carrier:Reset_MainBoard',dnp=True)
place('Connector_Generic:Conn_01x04','J2','SWD TEST PADS',381,201.93,{'1':'V_MODULE','2':'GND','3':'SWCLK','4':'SWDIO'},footprint='UWB_Carrier:SWD_4_TestPads',dnp=True)
text('Reset: hold LOW >=3 s. Main-board Q1/Q2 already open-drain.\nC4: approved 2.5/3.5 mm pitch; D<=8 mm footprint reused.\nSelect a free-stock part within this envelope; height TBD.\nSWD / UART test pads will be placed after module pin check.',273,220,1.2)
for i,(net,xx) in enumerate([('V_MODULE',50.8),('GND',86.36)],1):
    place('power:PWR_FLAG','#FLG0'+str(i),'PWR_FLAG',xx,125.73,{'1':net})
text('APPROVED POWER: retain JP4 shunt; leave J24 open. The earlier 5 V distribution proposal is CANCELLED.\nMain-board files are unchanged. Supply/sequence validation is still required. No manufacturing release at this stage.\nFootprint: vendor Eagle pad geometry remapped to manual pin numbers; top/bottom view confirmed by user.',15,246,1.3)

out = ROOT/(NAME+'.kicad_sch')
manifest = ROOT/'review'/'draft_hashes.json'
if manifest.exists():
    prev=json.loads(manifest.read_text())
    for fn,digest in prev.items():
        p=ROOT/fn
        if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise SystemExit('Manual edit detected: '+str(p))
elif out.exists():
    raise SystemExit('Existing draft has no generator manifest; refusing overwrite.')
(ROOT/'review').mkdir(exist_ok=True)
(ROOT/'UWB_Carrier.pretty').mkdir(exist_ok=True)
source_fp=ROOT.parent/'v0.4/Robot_V1.pretty/Capacitor_SMD__C_1206_3216Metric_Pad1.33x1.80mm_HandSolder.kicad_mod'
fp=psex(source_fp.read_text(encoding='utf-8'));fp[1]='C_1206_MainBoard'
(ROOT/'UWB_Carrier.pretty/C_1206_MainBoard.kicad_mod').write_text(sx(fp),encoding='utf-8')
reuse={'Header_1x06_MainBoard':'Connector_PinHeader_2.54mm__PinHeader_1x06_P2.54mm_Vertical','R_0805_MainBoard':'Resistor_SMD__R_0805_2012Metric_Pad1.20x1.40mm_HandSolder','CP_D8_P2p5_3p5_MainBoard':'CP_Radial_D8max_P2p5to3p5_Slotted','Reset_MainBoard':'Button_Switch_SMD__SW_SPST_PTS645Sx43SMTR92'}
for dest,source in reuse.items():
    a=psex((ROOT.parent/'v0.4/Robot_V1.pretty'/(source+'.kicad_mod')).read_text(encoding='utf-8'));a[1]=dest
    (ROOT/'UWB_Carrier.pretty'/(dest+'.kicad_mod')).write_text(sx(a),encoding='utf-8')
for dest,source in {'LED_1206':'LED_SMD.pretty/LED_1206_3216Metric.kicad_mod','MountingHole_3p2':'MountingHole.pretty/MountingHole_3.2mm_M3.kicad_mod'}.items():
    a=psex((Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')/source).read_text(encoding='utf-8'));a[1]=dest
    (ROOT/'UWB_Carrier.pretty'/(dest+'.kicad_mod')).write_text(sx(a),encoding='utf-8')
header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{RID}") (paper "A3") (title_block (title "MAUWBM carrier - discussion schematic") (date "2026-10-29") (rev "0.1-DISCUSSION") (company "ECE445 Team 55") (comment 1 "NOT FOR FABRICATION - USER DECISIONS PENDING"))'
out.write_text(header+'\n(lib_symbols\n'+'\n'.join(sx(libs[k]) for k in sorted(libs))+'\n)\n'+'\n'.join(nodes)+'\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))',encoding='utf-8')
project=ROOT/(NAME+'.kicad_pro')
if not project.exists():
    project.write_text(json.dumps({'meta':{'filename':project.name,'version':1},'schematic':{'drawing':{'default_text_size':50.0}}},indent=2))
(ROOT/'UWB_Carrier.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(sx([a[0],k.split(':')[1],*a[2:]]) for k,a in libs.items() if k.startswith('UWB_Carrier:'))+'\n)',encoding='utf-8')
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "UWB_Carrier") (type "KiCad") (uri "${KIPRJMOD}/UWB_Carrier.kicad_sym") (options "") (descr "Carrier discussion symbols")))')
(ROOT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "UWB_Carrier") (type "KiCad") (uri "${KIPRJMOD}/UWB_Carrier.pretty") (options "") (descr "Confirmed reusable main-board footprints")))')
for fn,cols,rows in [('Connections.csv',['Reference','Pin','PinName','Net'],assignments),('Draft_References.csv',['Reference','Value','Footprint','Status','Six_board_count'],[r for r in components if not r[0].startswith('#')])]:
    with (ROOT/fn).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(cols);w.writerows(rows)
manifest.write_text(json.dumps({out.name:hashlib.sha256(out.read_bytes()).hexdigest()},indent=2))
print('Created discussion schematic with',len(components),'symbols. No PCB outline, routing or manufacturing files generated.')
