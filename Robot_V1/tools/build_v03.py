"""Create the independent v0.3 schematic from the preserved v0.2 baseline.

Generated outputs are protected by hashes: stop if a teammate edited them in KiCad.
The v0.2 schematic and PCB are never overwritten. Requires the KiCad 10 libraries.
"""
from pathlib import Path
if (Path(__file__).resolve().parents[1]/'v0.3/review/Prototype1_Release.txt').exists():
    raise SystemExit('PROTO1 is released. Edit native files and release-aware tools; this historical generator is disabled.')
import copy, csv, hashlib, json, shutil, re
from build_schematic import psex, sx, one, children, sym, q, uid, Atom
import v03_layout as e

BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'v0.3'
OUT.mkdir(exist_ok=True)
manifest=OUT/'generated_manifest.json'
def digest(path):
    # Git may normalize CRLF/LF on another teammate's machine.
    return hashlib.sha256(path.read_text(encoding='utf-8').encode('utf-8')).hexdigest()
if manifest.exists():
    for name,expected_digest in json.loads(manifest.read_text()).items():
        f=OUT/name
        if not f.exists() or digest(f)!=expected_digest:
            raise SystemExit(f'Refusing to overwrite manual edits: {f}. Preserve and reconcile them first.')
e.ROOT=OUT
e.libs['power:GND']=sym('power:GND')
for row in csv.DictReader((BASE/'Connections.csv').open(encoding='utf-8-sig')):
    e.oldnets[(row['Reference'],row['Pin'])]=row['Net']
for f in sorted(BASE.glob('V02_*.kicad_sch')):
    a=psex(f.read_text(encoding='utf-8'))
    for lib in children(one(a,'lib_symbols'),'symbol'): e.libs[lib[1]]=lib
    for s in children(a,'symbol'):
        p={v[1]:v[2] for v in children(s,'property')}
        e.specs[(p['Reference'],int(one(s,'unit')[1]))]={'lib':one(s,'lib_id')[1], 'value':p['Value'], 'fp':p['Footprint'], 'dnp':one(s,'dnp')[1]=='yes'}

def drop(*refs):
    for mapping in (e.specs,e.oldnets):
        for k in list(mapping):
            if k[0] in refs: del mapping[k]
def net(ref,pin,value): e.oldnets[(ref,str(pin))]=value
def add(ref,lib,value,fp,nets,dnp=False):
    if lib not in e.libs: e.libs[lib]=sym(lib)
    e.specs[(ref,1)]={'lib':lib,'value':value,'fp':fp,'dnp':dnp}
    for pin,value in nets.items():
        if value: net(ref,pin,value)
def resistor(ref,value,a,b,dnp=False):
    add(ref,'Device:R',value,'Resistor_SMD:R_0805_2012Metric',{1:a,2:b},dnp)
def capacitor(ref,value,a,b='GND'):
    add(ref,'Device:C',value,'Capacitor_SMD:C_0805_2012Metric',{1:a,2:b})
def header(ref,n,value,nets,dnp=False):
    add(ref,f'Connector_Generic:Conn_01x{n:02}',value,f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02}_P2.54mm_Vertical',dict(enumerate(nets,1)),dnp)
def custom(name,pinrows,w=8,h=6):
    # pinrows: number, name, electrical type, x, y, angle (in a 1.27 mm grid).
    rows=[]
    for number,label,typ,x,y,angle in pinrows:
        rows.append(f'(pin {typ} line (at {x*1.27} {y*1.27} {angle}) (length 2.54) (name {q(label)} (effects (font (size 1 1)))) (number {q(number)} (effects (font (size 1 1)))))')
    a=psex(f'(symbol {q("Robot_V1:"+name)} (pin_names (offset 0.8)) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 15 0) (effects (font (size 1.7 1.7)))) (property "Value" {q(name)} (at 0 12 0) (effects (font (size 1.7 1.7)))) (symbol {q(name+"_0_1")} (rectangle (start {-w*1.27} {h*1.27}) (end {w*1.27} {-h*1.27}) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol {q(name+"_1_1")} '+''.join(rows)+'))')
    e.libs['Robot_V1:'+name]=a

# Remove only superseded circuitry. Keep reference designators of retained parts.
drop('F1','J5','J6','J7','J16','U6','U7','U8','Y1','C17','C18','C19','C20','C24','C27','C28','R15','R20','#FLG5','#FLG6')
net('J1',1,'BAT_FUSED'); e.specs[('J1',1)]['value']='F970 / EXTERNAL FUSE FIRST'
e.specs[('D1',1)]['value']='SSC54-E3/57T'
# Move MCU-facing logic and clamp references to the actual MCU supply.
for ref in ['U4','U5','R1','R2','R6','R8','C15','C16','R24','D2','D3']:
    for key,value in list(e.oldnets.items()):
        if key[0]==ref and value=='+3V3_PER':e.oldnets[key]='+3V3_MCU'
for r in ['R11','R12','R13','R14']:e.specs[(r,1)]['dnp']=True
for r in ['Q1','Q2','Q3','Q4']:e.specs[(r,1)]['value']='2N7002MTF'
net('J11',2,'RUN_AFTER_NC_LOOP');net('R9',1,'RUN_AFTER_NC_LOOP')
e.specs[('J11',1)]['value']='NC E-STOP LOOP'
net('R22',1,'BAT_SW')
e.specs[('R22',1)]['value']='100k 1%'
e.specs[('R23',1)]['value']='33k 1%'
e.specs[('J3',1)]['value']='EXT 6V CONVERTER'
e.specs[('J4',1)]['value']='EXT 5V CONVERTER'
add('J19','Connector_Generic:Conn_01x04','EXT 3.3V CONVERTER',e.specs[('J4',1)]['fp'],{1:'BAT_SW',2:'GND',3:'+3V3_MCU',4:'GND'})
add('#FLG7','power:PWR_FLAG','PWR_FLAG','',{1:'+3V3_MCU'})
capacitor('C29','10u / 25V','+3V3_MCU');capacitor('C30','100n','+3V3_MCU')

gpio_pin={0:27,1:39,2:38,3:15,4:4,5:5,6:6,7:7,8:12,9:17,10:18,11:19,12:20,13:21,14:22,15:8,16:9,17:10,18:11,19:13,20:14,21:23,35:28,36:29,37:30,38:31,39:32,40:33,41:34,42:35,43:37,44:36,45:26,46:16,47:24,48:25}
gpios=list(csv.DictReader((BASE/'review/V03_GPIO_proposed.csv').open(encoding='utf-8-sig')))
for row in gpios:
    row['Signal']={'USB_D_MINUS':'USB_DM_MCU','USB_D_PLUS':'USB_DP_MCU'}.get(row['Signal'],row['Signal'])
    if row['GPIO']=='36':row.update(Signal='RESERVED_GPIO36',Direction='Unused',Notes='Unconnected. Camera power uses manual JP1/JP2 shunts.')
mcu={1:'GND',2:'+3V3_MCU',3:'RESET_OK',40:'GND',41:'GND'}
mcu.update({gpio_pin[int(r['GPIO'])]:r['Signal'] for r in gpios if r['Direction']!='Unused'})
add('U9','RF_Module:ESP32-S3-WROOM-1','ESP32-S3-WROOM-1-N16','RF_Module:ESP32-S3-WROOM-1',mcu)
e.oldnets.pop(('U9','29'),None)
resistor('R29','10k','+3V3_MCU','RESET_OK');resistor('R30','10k','+3V3_MCU','BOOT')
for r,n in [('SW1','RESET_OK'),('SW2','BOOT')]:
    add(r,'Switch:SW_Push','PTS645SL43SMTR92LFS','Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92',{1:n,2:'GND'})
custom('TLV803EA30DBZ',[(1,'GND','power_in',0,-6,90),(2,'RESET_N','open_collector',10,0,180),(3,'VDD','power_in',0,6,270)],8,4)
add('U12','Robot_V1:TLV803EA30DBZ','TLV803EA30DBZR','Package_TO_SOT_SMD:SOT-23',{1:'GND',2:'RESET_OK',3:'+3V3_MCU'})
capacitor('C33','100n','+3V3_MCU')
header('J20',5,'UART DEBUG / 3.3V LOGIC',['GND','UART0_TX_DEBUG_OR_CAM','UART0_RX_DEBUG_OR_CAM','RESET_OK','BOOT'])

# USB VBUS is never connected to a board supply input. The shield is chassis-grounded here.
usb={p:'GND' for p in ['A1','A12','B1','B12','SH']}
usb.update({p:'USB_VBUS' for p in ['A4','A9','B4','B9']})
usb.update({'A5':'USB_CC1','B5':'USB_CC2','A6':'USB_DP_PORT','B6':'USB_DP_PORT','A7':'USB_DM_PORT','B7':'USB_DM_PORT'})
add('J21','Connector:USB_C_Receptacle_USB2.0_16P','USB4105-GF-A-060','Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',usb)
resistor('R31','5.1k','USB_CC1','GND');resistor('R32','5.1k','USB_CC2','GND')
add('U13','Power_Protection:TPD2E2U06DCK','TPD2E2U06DCKR','Package_TO_SOT_SMD:SOT-323_SC-70',{1:'USB_DM_PORT',2:'USB_DP_PORT',3:'GND'})
resistor('R33','22R','USB_DM_PORT','USB_DM_MCU');resistor('R34','22R','USB_DP_PORT','USB_DP_MCU')
add('Q5','Transistor_FET:2N7002','2N7002MTF','Package_TO_SOT_SMD:SOT-23',{1:'VBUS_GATE',2:'GND',3:'VBUS_PRESENT_N'})
resistor('R35','10k','USB_VBUS','VBUS_GATE');resistor('R36','100k','VBUS_GATE','GND');resistor('R37','10k','+3V3_MCU','VBUS_PRESENT_N')

# Dedicated watchdog and asynchronous latched motor disable.
custom('TPS3431SDRB',[(1,'VDD','power_in',0,8,270),(2,'CWD','input',-10,4,0),(3,'EN','input',-10,0,0),(4,'GND','power_in',0,-8,90),(5,'SET1','input',-10,-4,0),(6,'WDI','input',10,-4,180),(7,'WDO_N','open_collector',10,4,180),(8,'ENOUT','open_collector',10,0,180),(9,'EP','power_in',4,-8,90)])
add('U10','Robot_V1:TPS3431SDRB','TPS3431SDRBR','Robot_V1:TPS3431_DRB0008A',{1:'+3V3_MCU',2:'WDT_CWD',3:'+3V3_MCU',4:'GND',5:'+3V3_MCU',6:'WATCHDOG_HEARTBEAT',7:'WDO_N',9:'GND'})
add('U11','74xGxx:74LVC1G11','SN74LVC1G11DCKR','Package_TO_SOT_SMD:SOT-363_SC-70-6',{1:'RUN_AFTER_NC_LOOP',2:'GND',3:'WDO_N',4:'SAFE_CLEAR_N',5:'+3V3_MCU',6:'RESET_OK'})
resistor('R38','10k','+3V3_MCU','WDT_CWD');resistor('R39','10k','+3V3_MCU','WDO_N');resistor('R40','10k','WATCHDOG_HEARTBEAT','GND')
capacitor('C31','100n','+3V3_MCU');capacitor('C32','100n','+3V3_MCU')
for ref,n in [('R41','MOTOR_L_PWM'),('R42','MOTOR_R_PWM'),('R43','MOTOR_L_DIR')]:resistor(ref,'10k',n,'GND')

# Two central, independently streaming camera ports. Headers are fitted;
# removable power/serial shunts are absent until the actual modules are qualified.
header('J22',5,'CAM A / 5V / 3V3 UART',['+5V_CAM','GND','CAM_A_RX','CAM_A_TX',None])
header('J23',5,'CAM B / 5V / 3V3 UART',['+5V_CAM_B','GND','CAM_B_RX','CAM_B_TX',None])
header('JP1',2,'CAM A POWER / OPEN',['+5V_SYS','+5V_CAM'])
header('JP2',2,'CAM B POWER / OPEN',['+5V_SYS','+5V_CAM_B'])
add('JP3','Connector_Generic:Conn_02x03_Odd_Even','CAM UART SELECT / OPEN',
    'Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical',
    {1:'CAM_A_RX',2:'CAM_A_TX',3:'CAM_TX_SELECT',4:'CAM_RX_SELECT',5:'CAM_B_RX',6:'CAM_B_TX'})
# U16 protects the MCU side. Camera-side sequencing still requires qualification;
# series-link resistors are intentionally DNP, and JP3 is open by default.
resistor('R44','1k / DNP','DEBUG_TX_PORT','CAM_TX_SELECT',True)
resistor('R45','1k / DNP','DEBUG_RX_PORT','CAM_RX_SELECT',True)
capacitor('C34','10u / 25V','+5V_CAM');capacitor('C40','10u / 25V','+5V_CAM_B')
for ref in ['J14','J15']:e.specs[(ref,1)]['value']='UWB / CUSTOM UART HARNESS'
for ref in ['J17','J18']:e.specs[(ref,1)]['value']='Pololu 3692 / 7-pin'

# PCB power-domain corrections, 2026-10-08. Original simulations remain historical.
custom('TMUX1511PW',[(1,'SEL1','input',-12,16,0),(2,'S1','passive',-12,12,0),(3,'D1','passive',12,12,180),(4,'SEL2','input',-12,6,0),(5,'S2','passive',-12,2,0),(6,'D2','passive',12,2,180),(7,'GND','power_in',0,-24,90),(8,'D3','passive',12,-8,180),(9,'S3','passive',-12,-8,0),(10,'SEL3','input',-12,-4,0),(11,'D4','passive',12,-18,180),(12,'S4','passive',-12,-18,0),(13,'SEL4','input',-12,-14,0),(14,'VDD','power_in',0,24,270)],10,20)
def mux(ref,supply,enable,pairs):
    ns={7:'GND',14:supply}
    for sel,src,dst,pair in zip([1,4,10,13],[2,5,9,12],[3,6,8,11],pairs):
        ns[sel]=enable if pair else 'GND'
        ns[src],ns[dst]=pair if pair else ('GND','GND')
    add(ref,'Robot_V1:TMUX1511PW','TMUX1511PWR','Package_SO:TSSOP-14_4.4x5mm_P0.65mm',ns)
for ref,pin in [('R22',2),('R23',1),('C22',1)]:net(ref,pin,'VBAT_RAW')
e.specs[('R23',1)]['value']='49.9k 1%'
for ref,side in [('R26','L'),('R27','R')]:
    net(ref,2,'CURRENT_'+side+'_FILTER');e.specs[(ref,1)]['value']='10k 1%'
for ref,side in [('C25','L'),('C26','R')]:net(ref,1,'CURRENT_'+side+'_FILTER')
for ref in ['R5','R7']:e.specs[(ref,1)]['value']='2.87k 1%'
mux('U14','+3V3_MCU','RESET_OK',[('VBAT_RAW','VBAT_SENSE'),('CURRENT_L_FILTER','CURRENT_L_ADC'),('CURRENT_R_FILTER','CURRENT_R_ADC'),None])
capacitor('C35','100n','+3V3_MCU')
for ref,value,a in [('R46','100k','RESET_OK'),('R47','100k 1%','VBAT_SENSE'),('R48','8.2k 1%','CURRENT_L_FILTER'),('R49','8.2k 1%','CURRENT_R_FILTER'),('R50','100k 1%','CURRENT_L_ADC'),('R51','100k 1%','CURRENT_R_ADC')]:resistor(ref,value,a,'GND')
for ref,base in [('J14','UWB_A'),('J15','UWB_B')]:
    net(ref,3,base+'_TX_PORT');net(ref,4,base+'_RX_PORT')
mux('U15','+3V3_PER','IO_READY',[(n,n+'_PORT') for n in ['UWB_A_TX','UWB_A_RX','UWB_B_TX','UWB_B_RX']])
capacitor('C36','100n','+3V3_PER')
for ref in ['J17','J18']:
    net(ref,4,'I2C_SCL_PORT');net(ref,5,'I2C_SDA_PORT')
net('J8',3,'I2C_SDA_PORT');net('J8',4,'I2C_SCL_PORT')
# Remove the PER pullup path into MCU GPIO through the ToF shutdown controls.
for ref in ['R18','R19']:net(ref,1,'+3V3_MCU')
net('J20',2,'DEBUG_TX_PORT');net('J20',3,'DEBUG_RX_PORT')
mux('U16','+3V3_PER','IO_READY',[('I2C_SDA','I2C_SDA_PORT'),('I2C_SCL','I2C_SCL_PORT'),('UART0_TX_DEBUG_OR_CAM','DEBUG_TX_PORT'),('UART0_RX_DEBUG_OR_CAM','DEBUG_RX_PORT')])
capacitor('C37','100n','+3V3_PER')
add('U17','Robot_V1:TLV803EA30DBZ','TLV803EA30DBZR','Package_TO_SOT_SMD:SOT-23',{1:'GND',2:'PER_RESET_N',3:'+3V3_PER'})
capacitor('C38','100n','+3V3_PER')
add('U18','74xGxx:74LVC1G08','SN74LVC1G08DBVR','Package_TO_SOT_SMD:SOT-23-5',{1:'RESET_OK',2:'PER_RESET_N',3:'GND',4:'IO_READY',5:'+3V3_MCU'})
capacitor('C39','100n','+3V3_MCU')
resistor('R52','10k','+3V3_PER','PER_RESET_N');resistor('R53','100k','PER_RESET_N','GND');resistor('R54','47k','IO_READY','GND')
resistor('R55','10k','+3V3_PER','I2C_SDA_PORT');resistor('R56','10k','+3V3_PER','I2C_SCL_PORT')
resistor('R57','4.7k','+3V3_MCU','GND');resistor('R58','4.7k','+3V3_PER','GND')
for ref,signal in zip(['R59','R60','R61','R62','R63','R64'],['UWB_A_TX','UWB_A_RX','UWB_B_TX','UWB_B_RX','UART0_TX_DEBUG_OR_CAM','UART0_RX_DEBUG_OR_CAM']):resistor(ref,'100k',signal,'GND')
for ref,n in [('TP7','+3V3_MCU'),('TP8','RESET_OK'),('TP9','IO_READY'),('TP10','VBAT_SENSE'),('TP11','CURRENT_L_ADC'),('TP12','CURRENT_R_ADC')]:
    add(ref,'Connector:TestPoint',n,'TestPoint:TestPoint_Pad_D2.0mm',{1:n})

# Presentation symbols are twice the original size. Pin numbers, types, values
# and footprint assignments are preserved; all variants live in the project library.
# Scaling symbol geometry (rather than the page) also enlarges pins in KiCad itself.
def large_symbol(libid):
    a=copy.deepcopy(e.libs[libid]);oldname=libid.split(':')[1]
    name='View_'+re.sub(r'[^A-Za-z0-9_]','_',libid)
    def scale(node):
        if not isinstance(node,list) or not node:return
        if node[0] in ['at','start','end','center','mid','xy','size']:
            for i in [1,2]:
                if len(node)>i:
                    try:node[i]=Atom(str(round(float(node[i])*2,5)))
                    except ValueError:pass
        elif node[0] in ['length','radius','offset','width'] and len(node)>1:
            try:node[1]=Atom(str(round(float(node[1])*2,5)))
            except ValueError:pass
        for child in node:
            if isinstance(child,list):scale(child)
    scale(a)
    a[1]='Robot_V1:'+name
    for sub in children(a,'symbol'):
        sub[1]=name+sub[1][len(oldname):]
    e.libs[a[1]]=a
    return a[1]
variants={lib:large_symbol(lib) for lib in sorted({s['lib'] for s in e.specs.values()}|{'power:GND'})}
for spec in e.specs.values():spec['lib']=variants[spec['lib']]
e.GROUND_LIB=variants['power:GND']

# Freeze all assigned land patterns locally for a portable, reviewable PCB.
fp_source=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
(OUT/'Robot_V1.pretty').mkdir(exist_ok=True)
for spec in e.specs.values():
    if not spec['fp'] or spec['fp'].startswith('Robot_V1:'):continue
    lib,name=spec['fp'].split(':',1);local_name=lib+'__'+name
    a=psex((fp_source/(lib+'.pretty')/(name+'.kicad_mod')).read_text(encoding='utf-8'))
    a[1]=local_name
    if lib=='TerminalBlock_Phoenix':
        # Move the pin-1 triangle inward for terminals at the board edge.
        for poly in children(a,'fp_poly'):
            if one(poly,'layer')[1]=='F.SilkS':
                for point in children(one(poly,'pts'),'xy'):point[2]=Atom(str(float(point[2])-1))
    if lib=='Package_SO' and name=='VSSOP-8_2.3x2mm_P0.5mm':
        # TI DCU land pattern uses 0.30mm pads on 0.50mm pitch (0.20mm gap).
        for pad in children(a,'pad'):
            if pad[1]:
                one(pad,'size')[1:]=[Atom('0.85'),Atom('0.30')]
                one(pad,'at')[1]=Atom('-1.55' if float(one(pad,'at')[1])<0 else '1.55')
        a=[n for n in a if not (isinstance(n,list) and n[0] in ['fp_line','fp_rect'] and one(n,'layer')[1]=='F.CrtYd')]
        a.append(psex('(fp_rect (start -2.25 -1.4) (end 2.25 1.4) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))'))
    if lib=='RF_Module' and name=='ESP32-S3-WROOM-1':
        a=[n for n in a if not (isinstance(n,list) and n[0]=='pad' and n[1]=='41' and n[2]=='thru_hole')]
        # Replace, rather than overlap, the stock nine-window EP stencil.
        a=[n for n in a if not (isinstance(n,list) and n[0]=='pad' and n[1]=='' and one(n,'layers')==['layers','F.Paste'])]
        # Antenna overhang: assembly outline stays on Fab; omit edge-crossing silk.
        a=[n for n in a if not (isinstance(n,list) and n[0]=='fp_line' and one(n,'layer')[1]=='F.SilkS' and min(float(one(n,'start')[2]),float(one(n,'end')[2])) < -6.5)]
        for x in [-2.5,-.5]:
            for y in [1.46,3.46]:a.append(psex(f'(pad "" smd rect (at {x} {y}) (size 1.4 1.4) (layers "F.Paste"))'))
    (OUT/'Robot_V1.pretty'/(local_name+'.kicad_mod')).write_text(sx(a)+'\n',encoding='utf-8')
    spec['fp']='Robot_V1:'+local_name

# Local libraries include only symbols actually used by this revision.
local=[]
for name,a in e.libs.items():
    if name.startswith('Robot_V1:') and name in ({s['lib'] for s in e.specs.values()}|{e.GROUND_LIB}):
        a=copy.deepcopy(a);a[1]=name.split(':')[1];local.append(a)
(OUT/'Robot_V1.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor") '+'\n'.join(sx(a) for a in local)+')',encoding='utf-8')
for name in ['sym-lib-table','fp-lib-table']:
    shutil.copy2(BASE/name,OUT/name)
(OUT/'Robot_V1.pretty').mkdir(exist_ok=True)
shutil.copy2(BASE/'Robot_V1.pretty/DRV8874_PWP0016J_Thermal.kicad_mod',OUT/'Robot_V1.pretty/DRV8874_PWP0016J_Thermal.kicad_mod')
# No drill in solder pads. PCB-level 0.3 mm thermal vias connect outside EP.
driver_fp=OUT/'Robot_V1.pretty/DRV8874_PWP0016J_Thermal.kicad_mod'
a=psex(driver_fp.read_text(encoding='utf-8'))
a=[n for n in a if not (isinstance(n,list) and n[0]=='pad' and n[1]=='17' and (n[2]=='thru_hole' or (one(n,'layers') and 'B.Cu' in one(n,'layers'))))]
one(a,'descr')[1]='TI DRV8874 PWP0016J: copper 3.4x5mm, mask 2.46x3.55mm, split paste; no via in pad. Use PCB-level 0.3mm thermal vias outside solder land.'
one(a,'model')[1]='${KICAD10_3DMODEL_DIR}/Package_SO.3dshapes/HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm.step'
driver_fp.write_text(sx(a)+'\n',encoding='utf-8')
# TI DRB0008A land pattern, datasheet p29: x=+/-1.4, pitch .65, pad .6 x .31;
# exposed pad 1.5 x 1.75. No via-in-pad holes; thermal vias are a PCB-review task.
fp=['(footprint "TPS3431_DRB0008A" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
    '(descr "TI TPS3431 DRB0008A; 3x3mm, EP 1.5x1.75mm; verify stencil and thermal vias before fabrication")',
    '(fp_text reference "REF**" (at 0 -2.3) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
    '(fp_text value "TPS3431_DRB0008A" (at 0 2.4) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
    '(fp_rect (start -1.5 -1.5) (end 1.5 1.5) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))',
    '(fp_rect (start -1.95 -1.75) (end 1.95 1.75) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))',
    '(fp_circle (center -1.55 -1.55) (end -1.4 -1.55) (stroke (width 0.15) (type default)) (fill solid) (layer "F.SilkS"))']
for i in range(1,9):
    x=-1.4 if i<5 else 1.4;y=-.975+(i-1)*.65 if i<5 else .975-(i-5)*.65
    fp.append(f'(pad "{i}" smd roundrect (at {x} {y}) (size 0.6 0.31) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.16))')
fp.append('(pad "9" smd rect (at 0 0) (size 1.5 1.75) (layers "F.Cu" "F.Mask"))')
for x in [-.38,.38]:
    for y in [-.44,.44]:fp.append(f'(pad "" smd rect (at {x} {y}) (size 0.58 0.68) (layers "F.Paste"))')
fp.append('(model "${KIPRJMOD}/Robot_V1.3dshapes/TPS3431_DRB0008A_Envelope.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
(OUT/'Robot_V1.pretty/TPS3431_DRB0008A.kicad_mod').write_text('\n'.join(fp)+')',encoding='utf-8')
project=json.loads((OUT/'Robot_V1.kicad_pro').read_text())
project['sheets']=[]
if 'erc' in project:project['erc']['erc_exclusions']=[]
(OUT/'Robot_V1.kicad_pro').write_text(json.dumps(project,indent=2)+'\n',encoding='utf-8')

def places(p,rows):
    for row in rows:p.place(*row)

p=e.Page('V03_01_Power','01 - Battery and external power modules')
p.text('POWER / OFF-BOARD CONVERTERS',12,12,2.3)
places(p,[('J1',35,47,180),('D1',102,47),('J2',169,47),('C1',228,60),('C2',269,60)])
p.text('External fuse close to F970. Select holder/rating after measuring load.\nD1: Vishay SSC54-E3/57T, SMC. Validate dissipation under actual load.',12,72,1.5)
places(p,[('J3',55,108,180),('J4',157,108,180),('J19',260,108,180)])
p.text('6.0V MOTOR: >=3A target\n5.0V AUX: size for BOTH cameras + sensors\n3.3V MCU: >=1A target\nSet/test modules BEFORE connection.',12,131,1.5)
places(p,[('U1',181,177),('C3',113,177),('C4',224,177),('TP1',267,153),('TP2',298,153),('TP3',268,192),('TP4',246,211),('TP6',300,206)])
for i,r in enumerate(['#FLG1','#FLG2','#FLG3','#FLG4','#FLG7']):p.place(r,30+i*46,213)
p.text('J3/J4/J19: pin1 battery IN, pin2 GND, pin3 regulated OUT, pin4 GND; custom harnesses.\nU1 supplies UWB/ToF only. Validate AP2112 load/temperature; no phone charging.',12,229,1.5)

p=e.Page('V03_02_Controller','02 - ESP32-S3-N16 and reset')
p.text('ESP32-S3-N16 / SUPERVISED RESET / DEBUG',12,12,2.3)
places(p,[('U9',110,104),('C29',40,43),('C30',77,43),('R29',42,173),('R30',165,176),('SW1',87,202),('SW2',166,211),('U12',209,147),('C33',260,146),('J20',260,75)])
p.text('N16 pin map only; GPIO35..37 differ on N8R8. Antenna edge/keepout required.\nU12: 3.08V threshold / 200ms reset delay. Power the board during USB debugging.',12,235,1.5)

p=e.Page('V03_02B_USB','03 - Data-only USB and VBUS detection')
p.text('NATIVE USB / ESD / SELF-POWERED VBUS DETECTION',12,12,2.3)
places(p,[('J21',55,88),('U13',161,90),('R33',242,69,90),('R34',242,112,90),('R31',101,157),('R32',140,187),('Q5',233,184),('R35',186,167),('R36',191,207),('R37',285,165)])
p.text('USB_VBUS does not power any board supply. U13 has no VBUS connection.\nR33/R34 close to MCU; ESD close to connector. Firmware handles attach/detach.\nUse battery/bench power for USB Serial/JTAG. VBUS_PRESENT_N is active low.',12,234,1.5)

for i,u in enumerate(['U2','U3']):
    side='LEFT' if i==0 else 'RIGHT'
    p=e.Page('V03_03_Drivers' if i==0 else 'V03_03B_Right_Driver',f'{4+i:02} - {side.title()} DRV8874 motor stage')
    p.text(side+' MOTOR / CURRENT LIMIT / HARDWARE DISABLE',12,12,2.3)
    p.place(u,115,106)
    places(p,[(f'C{5+i*5}',202,79),(f'C{6+i*5}',266,49),(f'C{7+i*5}',217,156),(f'C{8+i*5}',276,156),(f'R{5+i*2}',51,168),(f'C{9+i*5}',114,173),(f'R{6+i*2}',49,55),(f'J{9+i}',278,110)])
    places(p,[(('R41' if i==0 else 'R42'),40,209),(('R43' if i==0 else 'R28'),164,208)])
    p.text('IMODE=0 / PMODE=0. MOTOR_ENABLE comes only from the safety latch.\nInitial current limit ~1.49A including ADC divider loading. Validate startup/stall.\nSolder exposed pad; review VM/ground loops. nSLEEP disable causes coasting.',12,235,1.5)

p=e.Page('V03_04_Safety','06 - Hardware watchdog and latched motor enable')
p.text('NC E-STOP + WATCHDOG + RESET -> LATCHED ENABLE',12,12,2.3)
places(p,[('J11',36,53,180),('R3',32,89),('R9',93,58),('U11',167,76),('U4',246,92),('R10',300,121),('R4',206,125),('C15',256,125),('C32',159,125),('TP5',304,75)])
places(p,[('U10',100,180),('R38',40,155),('R39',147,161),('R40',170,213),('C31',48,202)])
p.text('CLR_N = NC_LOOP AND WDO_N AND RESET_OK\nA low input clears Q immediately.\nClosing the loop or recovering heartbeat\ndoes not rearm: a new ARM rising edge is required.\n\nWDI: health-gated falling edges; nominal 200ms\n(170..230ms). Never feed from an unrelated timer.\nDisable coasts; vehicle stop time must be measured.',191,158,1.5)

p=e.Page('V03_05_Expansion','07 - Dual UWB and ToF')
p.text('DUAL UWB / TOF / I2C EXPANSION',12,12,2.3)
places(p,[('J14',78,49),('Q1',110,78),('R16',66,93),('J15',241,49),('Q2',276,78),('R17',233,93),('C21',162,47)])
places(p,[('J17',76,143),('Q3',110,196),('R18',37,193),('J18',243,143),('Q4',278,196),('R19',208,193),('R1',151,111),('R2',182,111),('J8',159,145)])
p.text('UWB: 3V3, GND, MCU TX, MCU RX, RESET_N, NC. Add adapter-local 100u + 100n.\nToF: VDD(NC), VIN, GND, SCL, SDA, XSHUT, GPIO(NC). Default shutdown.\nBoth UART headers are custom harnesses; they are not native MAUWBM sockets.',12,230,1.5)

p=e.Page('V03_05B_Camera','08 - Dual independent camera expansion')
p.split_nets={'CAM_TX_SELECT','CAM_RX_SELECT','+5V_SYS'}
p.text('DUAL ESP CAMERA / INDEPENDENT WIFI VIDEO',12,12,2.3)
places(p,[('J22',272,65),('J23',272,158),('JP1',65,46),('JP2',65,92),
          ('C34',153,45),('C40',153,91),('R44',57,149,90),('R45',57,191,90),('JP3',170,170)])
p.text('J22/J23: 1=5V, 2=GND, 3=camera RX, 4=camera TX, 5=NC. 3.3V UART only.\nFit headers; leave JP1/JP2 power shunts and JP3 selector OPEN by default.\nBoth cameras may stream independently after verifying the combined 5V budget.\nUART option: R44/R45 DNP until camera sequencing is reviewed. JP3 A: 1-3 + 2-4; B: 3-5 + 4-6.\nFit BOTH serial shunts to the SAME side, with power OFF. Unplug external J20 UART.\nU16 isolates MCU/PER power loss; it does NOT guarantee safety with a selected camera OFF.',12,223,1.35)

p=e.Page('V03_06_Feedback','09 - Encoder level conversion')
p.text('FOUR ENCODER CHANNELS / 5V TO 3.3V',12,12,2.3)
places(p,[('J12',43,55,180),('J13',43,145,180)])
for unit,x,y in [(1,130,50),(2,130,93),(3,130,136),(4,130,180),(5,242,85)]:p.place('U5',x,y,unit=unit)
places(p,[('R11',70,40),('R12',70,82),('R13',70,126),('R14',70,168),('C16',286,85)])
p.text('R11..R14 DNP: measure the encoder output type before fitting pullups.\nVerify FIT0450 harness pin order and continuity; do not rely on wire colors.\nSN74LVC125A buffers use the same 3.3V supply as the MCU.',12,230,1.5)

p=e.Page('V03_06B_ADC','10 - ADC1 voltage and current feedback')
p.text('ADC1 TELEMETRY / MOTOR CURRENT REFERENCE',12,12,2.3)
places(p,[('R22',43,80),('R23',90,95),('C22',137,95),('R24',43,177),('R25',90,192),('C23',137,192),('R26',192,72,90),('C25',233,112),('D2',281,85),('R27',192,167,90),('C26',233,207),('D3',281,180)])
p.text('ADC1 GPIO4/5/6: calibrate battery and motor-current readings.\nDivider: 100k / (49.9k || 100k), approximately 0.24975. Not a battery cutoff.\nU14 isolates ADCs until RESET_OK; new scaling and off-state tests required.\nFuture external ADC can use J8 I2C expansion; no duplicated onboard ADC.',12,236,1.5)

p=e.Page('V03_07_ADC_Isolation','11 - ADC powered-off isolation')
p.text('POWERED-OFF ADC ISOLATION / TMUX1511',12,12,2.3)
places(p,[('U14',161,112),('C35',215,40),('R46',40,46),('R47',262,68),('R48',65,116),('R49',65,180),('R50',262,120),('R51',262,176),('TP7',35,210),('TP8',80,210),('TP10',223,210),('TP11',265,210),('TP12',307,210)])
p.text('SEL follows supervised RESET_OK. All input nodes must remain below 3.6V with VDD off.\nCurrent paths: 10k series / 8.2k shunt / 100k output bleed. Calibrate altered ADC scaling.\n100k output bleeds bound 2uA switch leakage to 0.2V; validate real rail ramps on the bench.',12,240,1.4)
p=e.Page('V03_07B_UART_Isolation','12 - UWB powered-off isolation')
p.text('DUAL UWB / POWER-DOMAIN ISOLATION',12,12,2.3)
places(p,[('U15',160,110),('C36',230,40),('R57',40,42),('R58',85,42),('R59',55,85),('R60',55,125),('R61',55,165),('R62',55,205),('R63',275,113),('R64',275,183)])
p.text('U15 is powered from PER; IO_READY requires both rail supervisors.\nAll four UART paths disconnect when either domain is not ready.\nExternal modules must use board PER power and 3.3V logic; no 5V UART.\nReset outputs use open-drain NMOS and do not source the remote rail.',20,228,1.5)
p=e.Page('V03_07C_IO_Isolation','13 - I2C/debug isolation and rail qualification')
p.text('I2C + DEBUG ISOLATION / BOTH RAILS REQUIRED',12,12,2.3)
places(p,[('U16',231,113),('C37',278,207),('U17',55,50),('C38',102,44),('R52',25,112),('R53',64,112),('U18',114,168),('C39',55,211),('R54',304,186),('R55',282,57),('R56',306,76),('TP9',187,205)])
p.text('IO_READY = RESET_OK AND PER_RESET_N. Supervisor thresholds nominal 3.08V.\nDebug UART now requires MCU and PER supplies. J20 RESET/BOOT are open-drain controls only.\nI2C pullups: MCU 2.2k, PER 10k plus carrier pullups. Start at 100kHz; measure rise time.',12,240,1.4)

expected=set(e.specs)-set(e.placements)
if expected:raise RuntimeError(f'Unplaced symbols: {expected}')
for p in e.sheets:p.route();p.save()
nodes=[]
for i,p in enumerate(e.sheets):
    x=20 if i<7 else 219;y=65+(i%7)*25
    nodes.append(f'(sheet (at {x} {y}) (size 178 16) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0)) (uuid "{p.id}") (property "Sheetname" {q(p.title)} (at {x} {y-1.27} 0) (effects (font (size 2.5 2.5)) (justify left bottom))) (property "Sheetfile" {q(p.name+".kicad_sch")} (at {x} {y+17.27} 0) (effects (font (size 1.7 1.7)) (justify left top))) (instances (project "Robot_V1" (path "/{e.RID}" (page "{i+2}")))))')
for i,(y,size,text) in enumerate([(20,4.5,'ROBOT V1 / v0.3 - LARGE-SYMBOL REVIEW'),(38,2.5,'ESP32-S3-WROOM-1-N16 | External converters | Independent video'),(50,2.3,'Thirteen functional sheets; power-domain isolation and PCB draft.'),(251,2.5,'DRAFT - Not for fabrication. See PCB review and release gates.')]):
    nodes.append(f'(text {q(text)} (at 20 {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{uid("v03-cover"+str(i))}"))')
(OUT/'Robot_V1.kicad_sch').write_text(f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{e.RID}") (paper "A3") (title_block (title "Robot V1 - architecture and sheet index") (date "2026-10-08") (rev "0.3-DRAFT")) (lib_symbols) '+'\n'.join(nodes)+' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))',encoding='utf-8')
with (OUT/'Connections.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Sheet','Reference','Pin','PinName','Net']);w.writerows(e.assignments)
with (OUT/'BOM_draft.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','Footprint','Sheet','Assembly','Notes']);seen=set()
    for (r,u),(page,val,s) in e.placements.items():
        if r in seen or r.startswith('#'):continue
        seen.add(r);w.writerow([r,s['value'],s['fp'],page,'DNP' if s['dnp'] else 'FIT','Engineering draft; purchase and footprint review required'])
with (OUT/'GPIO.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(gpios[0]));w.writeheader();w.writerows(gpios)
from enrich_v03_bom import enrich
enrich()
names=[p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file() and 'review' not in p.relative_to(OUT).parts and (p.suffix in ['.kicad_sch','.kicad_sym','.kicad_mod','.kicad_pro','.csv'] or p.name.endswith('-lib-table'))]
manifest.write_text(json.dumps({n:digest(OUT/n) for n in sorted(names)},indent=2)+'\n')
print(f'Built {len(e.sheets)} functional sheets, {len(seen)} components, {len(e.assignments)} pin connections.')
