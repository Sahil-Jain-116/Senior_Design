"""Build v0.4 from the released v0.3 native symbols and connections.

Only v0.4 is written. The v0.3 native project is the authoritative input.
Do not rerun after manual edits without reviewing the generated diff.
"""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

from pathlib import Path
import copy, csv, json, shutil, hashlib
from build_schematic import psex, sx, one, children, uid, q, Atom
import v03_layout as e

BASE=Path(__file__).resolve().parents[1]
SRC=BASE/'v0.3'; OUT=BASE/'v0.4'
OUT.mkdir(exist_ok=True); (OUT/'review').mkdir(exist_ok=True)
e.ROOT=OUT; e.RID=uid('v04-root')
for f in SRC.glob('V03*.kicad_sch'):
    a=psex(f.read_text(encoding='utf-8'))
    for lib in children(one(a,'lib_symbols'),'symbol'): e.libs[lib[1]]=lib
    for s in children(a,'symbol'):
        p={v[1]:v[2] for v in children(s,'property')}
        e.specs[(p['Reference'],int(one(s,'unit')[1]))]={'lib':one(s,'lib_id')[1], 'value':p['Value'], 'fp':p.get('Footprint',''), 'dnp':one(s,'dnp')[1]=='yes'}
for r in csv.DictReader((SRC/'Connections.csv').open(encoding='utf-8-sig')):
    e.oldnets[r['Reference'],r['Pin']]=r['Net']

def drop(*refs):
    for m in [e.specs,e.oldnets]:
        for k in list(m):
            if k[0] in refs or k[0].startswith('#'): del m[k]
def net(r,p,n):
    if n is None:e.oldnets.pop((r,str(p)),None)
    else:e.oldnets[r,str(p)]=n
def replace_net(a,b):
    for k,n in list(e.oldnets.items()):
        if n==a:e.oldnets[k]=b
def val(r,v):
    for k in e.specs:
        if k[0]==r:e.specs[k]['value']=v
def clone(r,source,v,nets,fp=None,dnp=False):
    e.specs[r,1]=dict(e.specs[source,1],value=v,dnp=dnp)
    if fp:e.specs[r,1]['fp']=fp
    for p,n in nets.items():net(r,p,n)

drop('U1','U4','U10','U11','U17','J11','J4','J19','R4','R9','R24','R25',
     'R26','R27','R38','R39','R40','R44','R45','R48','R49','R50','R51',
     'R52','R53','R54','R55','R56','R57','R58','R59','R60','R61','R62','R63',
     'C3','C4','C15','C23','C25','C26','C31','C32','C38','D2','D3','TP4','TP9','TP11','TP12')
for n in ['+3V3_MCU','+3V3_PER']:replace_net(n,'+3V3')
for n in ['UWB_A_TX','UWB_A_RX','UWB_B_TX','UWB_B_RX','I2C_SDA','I2C_SCL']:replace_net(n+'_PORT',n)
replace_net('VREF_LIMIT','+3V3')
for pin in [38,5,6,30]:net('U9',pin,None)
for r in ['R5','R7']:val(r,'4.7k 1%')
for r in ['R3','R10','R16','R17','R18','R19']:val(r,'10k')
val('TP7','+3V3')
for r in ['C9','C14']:
    val(r,'100n / 50V');net(r,1,'+3V3')
val('C29','47u / 10V X5R');val('R23','100k 1%')
net('R22',2,'VBAT_MID')
clone('R65','R22','100k 1%',{1:'VBAT_MID',2:'VBAT_RAW'})
for p,n in {1:'RUN_REQUEST',2:'RESET_OK',3:'GND',4:'MOTOR_ENABLE',5:'+3V3'}.items():net('U18',p,n)

def mux(r,supply,enable,pairs):
    for k in list(e.oldnets):
        if k[0]==r:del e.oldnets[k]
    net(r,7,'GND');net(r,14,supply)
    for sel,src,dst,pair in zip([1,4,10,13],[2,5,9,12],[3,6,8,11],pairs):
        net(r,sel,enable if pair else 'GND')
        net(r,src,pair[0] if pair else 'GND');net(r,dst,pair[1] if pair else 'GND')
mux('U14','+3V3','RESET_OK',[('VBAT_RAW','VBAT_SENSE'),('UART0_TX_DEBUG_OR_CAM','DEBUG_TX_PORT'),('UART0_RX_DEBUG_OR_CAM','DEBUG_RX_PORT'),None])
# Each camera powers its own switch from its 3.3 V output. The main rail never
# feeds these returns. Main-board loss is independently isolated by U14.
mux('U15','CAM_A_3V3_RETURN','CAM_A_3V3_RETURN',[('CAM_A_TX_BUS','CAM_A_RX'),('CAM_A_RX_BUS','CAM_A_TX'),None,None])
mux('U16','CAM_B_3V3_RETURN','CAM_B_3V3_RETURN',[('CAM_B_TX_BUS','CAM_B_RX'),('CAM_B_RX_BUS','CAM_B_TX'),None,None])
net('C36',1,'CAM_A_3V3_RETURN');net('C37',1,'CAM_B_3V3_RETURN')
net('J22',5,'CAM_A_3V3_RETURN');net('J23',5,'CAM_B_3V3_RETURN')
for p,n in {1:'CAM_A_TX_BUS',2:'CAM_A_RX_BUS',3:'DEBUG_TX_PORT',4:'DEBUG_RX_PORT',5:'CAM_B_TX_BUS',6:'CAM_B_RX_BUS'}.items():net('JP3',p,n)
for r,s in [('R66','A'),('R67','B')]:clone(r,'R47','100k 1%',{1:f'CAM_{s}_RX',2:'GND'})
for r in ['J23','JP2','C40','U16','C37','R67','J8']:e.specs[r,1]['dnp']=True
val('U13','TPD2E2U06DCKR-TP')
val('J21','USB4105-GF-A-060');val('J22','ESP32-CAM A / CUSTOM 5-WIRE');val('J23','ESP32-CAM B / DNP')
val('JP1','CAM A POWER');val('JP2','CAM B POWER / DNP');val('JP3','UART A/B / REMOVE FOR DEBUG')
for r in ['J17','J18']:val(r,'VL53L4CD / HARNESS BY SIGNAL')

# Modules are secured to insulated main-board cradles with short soldered leads.
# No unverified vendor land pattern is represented as a direct-fit footprint.
clone('PS1','J3','DFR0570 / BOARD-MOUNTED',{1:'BAT_SW',2:'GND',3:'+3V3',4:'GND'},'Robot_V1:Module_WireMount_30x26')
clone('PS2','J3','DFR0753 / BOARD-MOUNTED',{1:'BAT_SW',2:'GND',3:'+5V_SYS',4:'GND'},'Robot_V1:Module_WireMount_30x26')

FPBASE=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
shutil.copytree(SRC/'Robot_V1.pretty',OUT/'Robot_V1.pretty',dirs_exist_ok=True)
if (SRC/'3dmodels').exists():shutil.copytree(SRC/'3dmodels',OUT/'3dmodels',dirs_exist_ok=True)
def localfp(lib,name):
    new=lib+'__'+name
    text=(FPBASE/(lib+'.pretty')/(name+'.kicad_mod')).read_text(encoding='utf-8')
    a=psex(text);a[1]=new
    (OUT/'Robot_V1.pretty'/(new+'.kicad_mod')).write_text(sx(a),encoding='utf-8')
    return 'Robot_V1:'+new
axial=localfp('Resistor_THT','R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal')
cap1206=localfp('Capacitor_SMD','C_1206_3216Metric_Pad1.33x1.80mm_HandSolder')
res0805=localfp('Resistor_SMD','R_0805_2012Metric_Pad1.20x1.40mm_HandSolder')
for (r,u),s in e.specs.items():
    if r.startswith('R'):
        if s['value'].split()[0]=='10k':s['fp']=axial;s['value']='10k'
        else:s['fp']=res0805
    if r.startswith('C') and s['value'].split()[0]=='100n':s['fp']=cap1206;s['value']='100n / 50V'

e.GROUND_LIB=next(k for k in e.libs if k.endswith('View_power_GND'))
flaglib=next(k for k in e.libs if k.endswith('View_power_PWR_FLAG'))
for i,n in enumerate(['GND','VMOTOR_6V','+3V3','CAM_A_3V3_RETURN','CAM_B_3V3_RETURN']):
    r='#FLG'+str(i+1);e.specs[r,1]={'lib':flaglib,'value':'PWR_FLAG','fp':'','dnp':False};net(r,1,n)
pages=[]
def page(name,title,rows,notes):
    p=e.Page(name,title);p.text(title.upper(),12,12,2)
    for row in rows:p.place(*row)
    p.text(notes,12,285 if name=='V04_09_Cameras' else 235,1.25)
    # Short named connections are intentional: each functional block has
    # explicit power, control and connector net names at its pins.
    for n,pts in p.ends.items():
        for pt in dict.fromkeys(pts):p.label(n,pt)
    p.save();path=OUT/(name+'.kicad_sch')
    t=path.read_text().replace('2026-10-08','2026-10-22').replace('0.3-DRAFT','0.4-PROTO2')
    if name=='V04_09_Cameras':t=t.replace('(paper "User" 440 340)','(paper "User" 440 400)')
    path.write_text(t,encoding='utf-8');pages.append(p)

page('V04_01_Power','01 - Battery and board-mounted power modules',[
 ('J1',40,50,180),('D1',105,50),('J2',175,50),('C1',240,57),('C2',285,57),
 ('J3',55,125,180),('PS1',160,125,180),('PS2',265,125,180),
 ('TP1',45,194),('TP2',100,194),('TP3',155,194),('TP7',210,194),('TP6',265,194),
 *[('#FLG'+str(i+1),35+i*60,217) for i in range(5)]],
 'External fuse BEFORE J1. J2 connects an external DC-rated master switch.\nPS1/PS2: insulated board-mounted cradles, short soldered leads, NOT direct-fit module pads.\nModule interface: 1=BAT_SW, 2=GND, 3=regulated OUT, 4=GND. Set external DFR0946 to 6.0V.\nDFR0570 uses battery input, never the 5V rail. No external emergency-stop circuit.')
page('V04_02_Controller','02 - ESP32-S3 N16 and supervised reset',[
 ('U9',110,104),('C29',40,43),('C30',77,43),('R29',42,173),('R30',165,176),('SW1',87,202),('SW2',166,211),('U12',209,147),('C33',260,146),('J20',260,75)],
 'N16 pin map only. GPIO2/5/6/36/37 unused. USB is self-powered; power board while debugging.\nUART0 debug shares camera selector JP3. Remove BOTH JP3 shunts before using J20.\nJ20: GND, MCU TX, MCU RX, RESET, BOOT. External reset/boot must be open-drain.\nC29: purchased Murata 47uF/10V X5R; prototype bias qualification documented separately.')
page('V04_03_USB','03 - USB-C data and VBUS detection',[
 ('J21',55,88),('U13',161,90),('R33',242,69,90),('R34',242,112,90),('R31',101,157),('R32',140,187),('Q5',233,184),('R35',186,167),('R36',191,207),('R37',285,165)],
 'USB_VBUS does not supply the board. Battery or regulated bench input required.\nU13 is the purchased TECH PUBLIC TPD2E2U06DCKR-TP, not the TI original.\nUSB full-speed only. Keep ESD at socket, series resistors at MCU.\nVBUS_PRESENT_N is active low; firmware must detach when VBUS disappears.')
for i,u in enumerate(['U2','U3']):
    page(f'V04_0{4+i}_Driver',f'0{4+i} - {"Left" if i==0 else "Right"} DRV8874 motor stage',[
      (u,115,106),(f'C{5+i*5}',202,79),(f'C{6+i*5}',266,49),(f'C{7+i*5}',217,156),(f'C{8+i*5}',276,156),
      (f'R{5+i*2}',51,168),(f'C{9+i*5}',114,173),(f'R{6+i*2}',49,55),(f'J{9+i}',278,110),
      ('R41' if i==0 else 'R42',40,209),('R43' if i==0 else 'R28',164,208)],
      'VREF=3.3V; RIPROPI=4.7k, 1%. Nominal limit 1.56A; include mirror/supply tolerances.\nNo current telemetry. Do not reuse v0.3 firmware current constants. IMODE=0, PMODE=0.\nMOTOR_ENABLE = RUN_REQUEST AND RESET_OK; nSLEEP low coasts.\n22nF charge-pump flying cap and 100nF VCP cap remain per TI requirements.')
page('V04_06_Sensors','06 - Dual UWB, dual ToF and optional I2C',[
 ('J14',78,49),('Q1',110,78),('R16',66,93),('J15',241,49),('Q2',276,78),('R17',233,93),('C21',162,47),
 ('J17',76,143),('Q3',110,196),('R18',37,193),('J18',243,143),('Q4',278,196),('R19',208,193),('R1',151,111),('R2',182,111),('J8',159,145)],
 'All sensors use the same +3V3 rail as MCU; no separately powered sensor harnesses.\nUWB: 3V3, GND, MCU TX, MCU RX, RESET_N, NC. Module-local 100uF + 100nF required.\nToF harness: NC, VIN(3V3), GND, SCL, SDA, XSHUT, NC. Wire Adafruit/Pololu by signal.\nDefault ToF shutdown; assign separate I2C addresses each boot. J8 is DNP.')
rows=[('J12',43,55,180),('J13',43,145,180)]
rows += [('U5',x,y,0,u) for u,x,y in [(1,130,50),(2,130,93),(3,130,136),(4,130,180),(5,242,85)]]
rows += [('R11',70,40),('R12',70,82),('R13',70,126),('R14',70,168),('C16',286,85)]
page('V04_07_Encoders','07 - Encoder input level conversion',rows,
 'SN74LVC125A translates four encoder channels from 5V to 3.3V.\nR11..R14 remain DNP unless actual encoder outputs require pull-ups.\nFIT0450 motor and encoder connectors are separate; continuity-check cable pinout.\nRetain buffer powered-off input tolerance; do not wire 5V encoder outputs to ESP32.')
page('V04_08_Control','08 - Battery sensing, UART isolation and motor enable',[
 ('R22',35,60),('R65',75,60),('R23',115,83),('C22',155,83),('U14',230,100),('C35',290,44),('R47',290,100),
 ('R46',45,138),('R64',290,155),('U18',153,181),('C39',205,181),('R3',70,190),('R10',262,205),('TP5',270,190),('TP8',45,205),('TP10',300,206)],
 'VBAT: 2x100k upper, 100k lower, 100k ADC bleed; gain=0.2 nominal with U14 on.\nAt 8.4V: ADC=1.68V on; raw=2.8V with U14 off. Calibrate ADC1 GPIO4.\nU14 channels 2/3 isolate shared debug/camera UART when main 3V3 is off or reset.\nFirmware must start STOPPED, require fresh START, and clear RUN on link timeout/fault.\nNo independent watchdog or fault latch. Hardware alone cannot detect a frozen control task.')
page('V04_09_Cameras','09 - Camera power and selectable UART',[
 ('J22',285,53),('JP1',45,48),('C34',95,48),('U15',190,83),('C36',240,38),('R66',285,97),
 ('J23',285,193),('JP2',45,173),('C40',95,173),('U16',190,211),('C37',240,167),('R67',285,237),('JP3',57,234)],
 'Custom 5-wire harness: 1=5V, 2=GND, 3=CAM RX, 4=CAM TX, 5=CAM 3V3 OUTPUT RETURN.\nPin5 powers only that camera UART switch. NEVER connect it to main +3V3.\nJP3 selects A: 1-3/2-4; B: 3-5/4-6. Fit both shunts to SAME side with power off.\nRemove both JP3 shunts for external UART debug; no simultaneous debug transmitter.\nCamera B circuitry is DNP. Cameras process video independently; UART is 3.3V logic.')

if set(e.specs)!=set(e.placements):raise RuntimeError(('unplaced',set(e.specs)-set(e.placements)))
nodes=[]
for i,p in enumerate(pages):
    x=20+(i//5)*200;y=65+(i%5)*33
    nodes.append(f'(sheet (at {x} {y}) (size 175 20) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0)) (uuid "{p.id}") (property "Sheetname" {q(p.title)} (at {x} {y-1.27} 0) (effects (font (size 2 2)) (justify left bottom))) (property "Sheetfile" {q(p.name+".kicad_sch")} (at {x} {y+21.27} 0) (effects (font (size 1.5 1.5)) (justify left top))) (instances (project "Robot_V1" (path "/{e.RID}" (page "{i+2}")))))')
for y,t,size in [(20,'ROBOT V1 / v0.4 PROTO2',4),(35,'Assembly simplification from released v0.3 / Team 55',2),(47,'One 3.3V rail / onboard dual DRV8874 / independently powered cameras',1.8),(253,'Engineering prototype. See checks, assembly notes and firmware contract before use.',1.8)]:
    nodes.append(f'(text {q(t)} (at 20 {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{uid(t)}"))')
(OUT/'Robot_V1.kicad_sch').write_text(f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{e.RID}") (paper "A3") (title_block (title "Robot V1 v0.4") (date "2026-10-22") (rev "0.4-PROTO2")) (lib_symbols) '+'\n'.join(nodes)+' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))',encoding='utf-8')
(OUT/'Robot_V1.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor") '+ '\n'.join(sx([a[0],k.split(':')[1],*a[2:]]) for k,a in e.libs.items())+')',encoding='utf-8')
for name in ['sym-lib-table','fp-lib-table']:shutil.copy2(SRC/name,OUT/name)
project=json.loads((SRC/'Robot_V1.kicad_pro').read_text())
project.setdefault('erc',{})['erc_exclusions']=[]
(OUT/'Robot_V1.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
with (OUT/'Connections.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Sheet','Reference','Pin','PinName','Net']);w.writerows(e.assignments)
with (OUT/'BOM.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','Footprint','Sheet','Assembly']);seen=set()
    for (r,u),(page_,v,s) in e.placements.items():
        if r in seen or r.startswith('#'):continue
        seen.add(r);w.writerow([r,s['value'],s['fp'],page_,'DNP' if s['dnp'] else 'FIT'])
(OUT/'review/Design_Input_Hashes.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in SRC.glob('*.kicad_*')},indent=2))
print('v0.4:',len(seen),'components,',len(e.assignments),'pin assignments')
