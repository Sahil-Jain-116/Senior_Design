"""Generate an editable KiCad 10 engineering draft, using installed library symbols.
Run with Python 3.12. Deterministic UUIDs; no changes outside Robot_V1.
"""
from pathlib import Path
import re, json, uuid, copy, csv, math

ROOT=Path(__file__).resolve().parents[1]
LIB=Path('C:/Program Files/KiCad/10.0/share/kicad/symbols')
PROJECT='Robot_V1'
NS=uuid.UUID('693f5c75-1645-49f5-9dc2-5f50c55870ed')
def uid(s): return str(uuid.uuid5(NS,s))
def q(s): return json.dumps(str(s),ensure_ascii=False)
def parse(text):
    tokens=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',text)
    stack=[]; root=None
    for t in tokens:
        if t=='(':
            a=[]
            if stack: stack[-1].append(a)
            else: root=a
            stack.append(a)
        elif t==')': stack.pop()
        else: stack[-1].append(json.loads(t) if t.startswith('"') else t)
    return root
def children(a,k): return [x for x in a if isinstance(x,list) and x and x[0]==k]
def one(a,k): return next((x for x in a if isinstance(x,list) and x and x[0]==k),None)
def emit(a):
    # All atoms are strings; known keywords/numbers bare, text fields quoted below.
    if not isinstance(a,list):
        if re.fullmatch(r'-?\d+(?:\.\d+)?',a): return a
        return q(a)
    return '('+' '.join((a[0],*(emit(x) for x in a[1:])))+')'
# Preserve KiCad atom/text distinction with a tiny separate serializer.
class Atom(str): pass
def psex(text):
    ts=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',text); st=[]; root=None
    for t in ts:
        if t=='(':
            a=[]
            if st:st[-1].append(a)
            else:root=a
            st.append(a)
        elif t==')':st.pop()
        else:st[-1].append(json.loads(t) if t.startswith('"') else Atom(t))
    return root
def sx(a):
    if isinstance(a,list):return '('+' '.join(sx(x) for x in a)+')'
    return str(a) if isinstance(a,Atom) else q(a)
cache={}; used={}; BOM=[]; CONNECTIONS=[]
def sym(libid):
    if libid in used:return used[libid]
    lib,name=libid.split(':')
    if lib not in cache:cache[lib]={s[1]:s for s in children(psex((LIB/(lib+'.kicad_sym')).read_text(encoding='utf-8')),'symbol')}
    def resolve(n):
        a=copy.deepcopy(cache[lib][n]); ext=one(a,'extends')
        if ext:
            base=resolve(ext[1]); props={x[1]:x for x in children(a,'property')}
            base=[x for x in base if not (isinstance(x,list) and x[0]=='property' and x[1] in props)]
            base.extend(props.values()); old=base[1];base[1]=n
            for c in children(base,'symbol'): c[1]=c[1].replace(old+'_',n+'_',1)
            a=base
        return a
    a=resolve(name);a[1]=libid;used[libid]=a;return a
def custom(name,pins,w=15.24):
    # pins = number,name,type,side; left/right, equally spaced.
    counts={s:sum(p[3]==s for p in pins) for s in ('L','R')};h=max(counts.values())*2.54/2+2.54
    body=f'(symbol "Robot_V1:{name}" (pin_names (offset 0.8)) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 {h+5.08} 0) (effects (font (size 1.27 1.27)))) (property "Value" "{name}" (at 0 {h+2.54} 0) (effects (font (size 1.27 1.27)))) (symbol "{name}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol "{name}_1_1"'
    ix={'L':0,'R':0}
    for num,pn,typ,side in pins:
        y=(counts[side]-1)*1.27-ix[side]*2.54;ix[side]+=1
        x= -w-5.08 if side=='L' else w+5.08;ang=0 if side=='L' else 180
        body+=f'(pin {typ} line (at {x} {y} {ang}) (length 5.08) (name {q(pn)} (effects (font (size 1 1)))) (number {q(num)} (effects (font (size 1 1)))))'
    body+='))';used['Robot_V1:'+name]=psex(body)

custom('DRV8874PWP',[(str(n),name,typ,side) for n,name,typ,side in [
 (1,'EN/PWM','input','L'),(2,'PH/DIR','input','L'),(3,'nSLEEP','input','L'),(4,'nFAULT','open_collector','L'),(5,'VREF','input','L'),(6,'IPROPI','output','L'),(7,'IMODE','input','L'),(16,'PMODE','input','L'),
 (11,'VM','power_in','R'),(12,'VCP','passive','R'),(13,'CPH','passive','R'),(14,'CPL','passive','R'),(8,'OUT1','output','R'),(10,'OUT2','output','R'),(9,'PGND','power_in','R'),(15,'GND','power_in','R'),(17,'EP','power_in','R')]])
custom('SN74LVC1G74DCU',[(str(n),name,typ,side) for n,name,typ,side in [(1,'CLK','input','L'),(2,'D','input','L'),(6,'nCLR','input','L'),(7,'nPRE','input','L'),(5,'Q','output','R'),(3,'nQ','output','R'),(8,'VCC','power_in','R'),(4,'GND','power_in','R')]],10.16)

ROOTID=uid('root'); sheet_ids={}; counter={}
def ref(prefix):counter[prefix]=counter.get(prefix,0)+1;return prefix+str(counter[prefix])
class Sheet:
    def __init__(self,name,title,page):
        self.name=name;self.title=title;self.page=page;self.id=uid(name);self.nodes=[];self.libs=set();self.n=0
        sheet_ids[name]=uid('sheet-'+name)
    def ident(self,typ):self.n+=1;return uid(self.name+typ+str(self.n))
    def text(self,t,x,y,size=1.4):
        self.nodes.append(f'(text {q(t)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{self.ident("text")}"))')
    def label(self,n,x,y,ang=0):
        # Global labels make sheet-to-sheet connectivity explicit.
        self.nodes.append(f'(global_label {q(n)} (shape bidirectional) (at {x} {y} {ang}) (effects (font (size 1 1)) (justify {"left" if ang==0 else "right"})) (uuid "{self.ident("label")}") (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes))))')
    def wire(self,x1,y1,x2,y2):
        self.nodes.append(f'(wire (pts (xy {x1} {y1}) (xy {x2} {y2})) (stroke (width 0) (type default)) (uuid "{self.ident("wire")}"))')
    def place(self,libid,r,value,x,y,nets,fp=None,unit=1,dnp=False,info=''):
        x=round(round(x/1.27)*1.27,4);y=round(round(y/1.27)*1.27,4)
        a=sym(libid);self.libs.add(libid);ident=uid('component-'+r+'-'+str(unit));pins=[]
        for sub in children(a,'symbol'):
            m=re.search(r'_(\d+)_(\d+)$',sub[1])
            if m and int(m[1]) in (0,unit):pins+=children(sub,'pin')
        if fp is None:
            pp=next((p for p in children(a,'property') if p[1]=='Footprint'),None);fp=pp[2] if pp else ''
        # Determine component text from its pin bounds.
        coords=[one(p,'at') for p in pins];top=min((y-float(c[2]) for c in coords),default=y)-5.08
        ispass=libid.startswith('Device:') and len(pins)==2
        tx=x+6.35 if ispass else x;ty=y-2.54 if ispass else top-2.54
        just='(justify left)' if ispass else ''
        props=f'(property "Reference" {q(r)} (at {tx} {ty} 0) (effects (font (size 1.2 1.2)) {just})) (property "Value" {q(value)} (at {tx} {ty+2.54} 0) (effects (font (size 1.05 1.05)) {just})) (property "Footprint" {q(fp)} (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))'
        inst=f'(symbol (lib_id {q(libid)}) (at {x} {y} 0) (unit {unit}) (in_bom yes) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid "{ident}") {props}'
        for p in pins:
            number=one(p,'number')[1];at=one(p,'at');px=round(x+float(at[1]),4);py=round(y-float(at[2]),4);angle=int(at[3]);net=nets.get(number)
            inst+=f'(pin {q(number)} (uuid "{uid("pin-"+r+"-"+number)}"))'
            if net is None:
                self.nodes.append(f'(no_connect (at {px} {py}) (uuid "{self.ident("nc")}"))')
            else:
                dx,dy={0:(-7.62,0),180:(7.62,0),90:(0,7.62),270:(0,-7.62)}[angle]
                ex=round(px+dx,4);ey=round(py+dy,4);self.wire(px,py,ex,ey)
                self.label(net,ex,ey,180 if dx<0 else 0)
                CONNECTIONS.append([self.name,r,number,one(p,'name')[1],net])
        inst+=f'(instances (project "{PROJECT}" (path "/{ROOTID}/{sheet_ids[self.name]}" (reference {q(r)}) (unit {unit})))))';self.nodes.append(inst)
        if not any(b[0]==r for b in BOM):BOM.append([r,value,fp,self.name,'DNP' if dnp else 'FIT',info])
        return r
    def passive(self,kind,value,x,y,n1,n2,fp=None,dnp=False):
        r=ref({'R':'R','C':'C','C_Polarized':'C','D_Schottky':'D','D_TVS':'D','Fuse':'F','Crystal':'Y'}[kind]);
        if fp is None:fp={'R':'Resistor_SMD:R_0805_2012Metric','C':'Capacitor_SMD:C_0805_2012Metric','C_Polarized':'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm','Crystal':'Crystal:Crystal_HC49-U_Vertical','D_Schottky':'Diode_SMD:D_SMC','D_TVS':'Diode_SMD:D_SMB','Fuse':''}[kind]
        return self.place('Device:'+kind,r,value,x,y,{'1':n1,'2':n2},fp,dnp=dnp)
    def conn(self,value,x,y,nets,pitch=2.54):
        n=len(nets);fp=f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical'
        if any(v in value for v in ['BATTERY','MASTER SWITCH','EXTERNAL 6V','EXTERNAL 5V','FIT0450 MOTOR']):
            fp=f'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-{n}-5.08_1x{n:02d}_P5.08mm_Horizontal'
        return self.place(f'Connector_Generic:Conn_01x{n:02d}',ref('J'),value,x,y,{str(i+1):v for i,v in enumerate(nets)},fp,info='Harness pinout defined here; verify mating part before PCB')
    def cap(self,value,x,y,net):return self.passive('C',value,x,y,net,'GND')
    def flag(self,net,x,y):self.place('power:PWR_FLAG',ref('#FLG'),'PWR_FLAG',x,y,{'1':net},'')
    def save(self):
        header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{self.id}") (paper "A3") (title_block (title {q(self.name.replace("_"," "))}) (date "2026-10-02") (rev "0.1-DRAFT") (company "ECE445 / Three-robot controller") (comment 1 "DRAFT - NOT FOR FABRICATION"))'
        text=header+'\n(lib_symbols\n'+'\n'.join(sx(used[k]) for k in sorted(self.libs))+'\n)\n'+'\n'.join(self.nodes)+'\n(embedded_fonts no))'
        (ROOT/(self.name+'.kicad_sch')).write_text(text,encoding='utf-8')

def by_name(libid,mapping):
    a=sym(libid);result={}
    for sub in children(a,'symbol'):
        for p in children(sub,'pin'):
            name=one(p,'name')[1]
            if name in mapping:result[one(p,'number')[1]]=mapping[name]
    return result

def build():
    sheets=[]
    p=Sheet('01_Power','01 / Battery, external converters and logic power',2);sheets.append(p)
    p.text('INPUT: NP-F970 (2S), full charge 8.4 V. Charger stays OFF BOARD.',15,15,1.8)
    p.conn('BATTERY / NP-F holder',40,45,['BAT_RAW','GND'])
    p.passive('Fuse','4A preliminary / holder TBD',85,45,'BAT_RAW','BAT_FUSED')
    p.passive('D_Schottky','SS54 / verify thermal loss',135,45,'BAT_PROTECTED','BAT_FUSED')
    p.conn('EXTERNAL MASTER SWITCH',195,45,['BAT_PROTECTED','BAT_SW'])
    p.passive('C_Polarized','470u / 16V',260,45,'BAT_SW','GND')
    p.cap('100n / 25V',320,45,'BAT_SW')
    p.text('Series diode is conservative reverse protection. Verify heat and low-battery headroom.\nF1 rating must match measured load, battery plate, wire and connector limits.',15,78)
    p.conn('TO EXTERNAL 6V BUCK',45,120,['BAT_SW','GND','VMOTOR_6V','GND'])
    p.conn('TO EXTERNAL 5V BUCK',150,120,['BAT_SW','GND','+5V_SYS','GND'])
    p.text('Converters are off-board modules. Harness order is OUR order.\n6V motor target: >=4A continuous; 5V logic target: >=2A.\nVerify dropout and regenerative bus rise before release.',230,105)
    p.flag('BAT_SW',40,158);p.flag('VMOTOR_6V',100,158);p.flag('+5V_SYS',165,158);p.flag('GND',220,158)
    p.conn('REMOVE SHUNT BEFORE DEVKIT USB POWER',60,205,['+5V_SYS','+5V_DEV'])
    p.text('JUMPER IS MANUAL SOURCE ISOLATION, NOT AUTOMATIC POWER OR-ing.\nBattery operation: shunt fitted; no powered USB cable.\nUSB programming: shunt removed; USB supplies DevKit only.\nPeripheral rail still requires 5V SYS; do not access unpowered peripherals.',15,235)
    p.place('Regulator_Linear:AP2112K-3.3',ref('U'),'AP2112K-3.3',185,205,{'1':'+5V_SYS','2':'GND','3':'+5V_SYS','4':None,'5':'+3V3_PER'})
    p.cap('1u / 10V',255,205,'+5V_SYS');p.cap('4.7u / 10V',315,205,'+3V3_PER')
    p.text('Peripheral LDO is separate from DevKit 3V3.\nInitial continuous load budget <=200mA; validate peaks/heat.\nIf exceeded, replace with external 3V3 buck, not a bigger load.',225,238)

    s=Sheet('02_Controller','02 / ESP32-S3 DevKitC-1-N8R8 socket and pin allocation',3);sheets.append(s)
    gpio={1:'RUN_REQUEST',2:'ARM_PULSE',4:'CAM_D0',5:'CAM_D1',6:'CAM_D2',7:'CAM_D3',8:'I2C_SDA',9:'I2C_SCL',10:'CAM_D4',11:'CAM_D5',12:'CAM_D6',13:'CAM_D7',14:'CAM_PCLK',15:'CAM_VSYNC',16:'CAM_HREF',17:'CAM_XCLK',18:'MOTOR_L_PWM',21:'MOTOR_L_DIR',39:'ENC_L_A',40:'ENC_L_B',41:'ENC_R_A',42:'ENC_R_B',47:'MOTOR_R_PWM',48:'MOTOR_R_DIR'}
    left=['3V3_DEV','3V3_DEV',None,4,5,6,7,15,16,17,18,8,None,None,9,10,11,12,13,14,'+5V_DEV','GND']
    right=['GND',None,None,1,2,42,41,40,39,None,None,None,None,None,None,48,47,21,None,None,'GND','GND']
    conv=lambda a:[gpio.get(v) if isinstance(v,int) else v for v in a]
    s.conn('DEVKIT J1 / LEFT / 1x22 SOCKET',95,65,conv(left))
    s.conn('DEVKIT J3 / RIGHT / 1x22 SOCKET',220,65,conv(right))
    # Female sockets, not male pin headers, on carrier.
    for row in BOM:
        if row[3]==s.name and row[0].startswith('J'):
            old=row[2];new=old.replace('Connector_PinHeader','Connector_PinSocket').replace('PinHeader','PinSocket');row[2]=new
            s.nodes=[n.replace(q(old),q(new)) for n in s.nodes]
    s.text('TARGET DEVKIT HARDWARE REVISION: v1.1 (RGB LED on GPIO38).\nGPIO48 is MOTOR_R_DIR: v1.0 boards have LED on 48, review before substitution.\nGPIO35/36/37 reserved for N8R8 PSRAM. No external connections.\nGPIO0/3/45/46 strapping pins left untouched.\nNative USB 19/20 and UART0 43/44 reserved for debugging.\nSocket row spacing and board outline must match actual purchased board.',15,145,1.4)
    s.passive('R','2.2k',305,60,'+3V3_PER','I2C_SDA');s.passive('R','2.2k',365,60,'+3V3_PER','I2C_SCL')
    s.passive('R','10k',305,115,'RUN_REQUEST','GND');s.passive('R','10k',365,115,'ARM_PULSE','GND')
    s.text('I2C bus: 400kHz target; evaluate capacitance and module pullups.\nSC16IS752 bridge uses I2C and supplies both UWB UARTs + 8 slow GPIO.\nThis replaces TCA9535 to avoid GPIO/boot/USB conflicts.\nFast camera signals, PWM and encoder signals go directly to S3.',15,207)
    s.conn('I2C EXPANSION / IMU',310,215,['+3V3_PER','GND','I2C_SDA','I2C_SCL'])
    s.flag('+5V_DEV',175,228);s.flag('3V3_DEV',175,248)
    with (ROOT/'GPIO.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['GPIO','Signal']);w.writerows(sorted(gpio.items()))

    s=Sheet('03_Motor_Safety','03 / Two motor drivers, current limit and latched emergency disable',4);sheets.append(s)
    driverfp='Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask2.46x2.31mm_ThermalVias'
    for side,x in [('L',80),('R',275)]:
        pre='MOTOR_'+side;cp='CP_'+side
        nets={'1':pre+'_PWM','2':pre+'_DIR','3':'MOTOR_ENABLE','4':'FAULT_'+side+'_N','5':'VREF_LIMIT','6':'CURRENT_'+side,'7':'GND','16':'GND','11':'VMOTOR_6V','12':cp+'_VCP','13':cp+'_H','14':cp+'_L','8':pre+'_OUT1','10':pre+'_OUT2','9':'GND','15':'GND','17':'GND'}
        s.place('Robot_V1:DRV8874PWP',ref('U'),'DRV8874PWPR',x,62,nets,driverfp)
        s.passive('C','22n / 25V',x-40,120,cp+'_H',cp+'_L')
        s.passive('C','100n / 25V',x+25,120,cp+'_VCP','VMOTOR_6V')
        s.cap('100n / 25V',x-40,172,'VMOTOR_6V')
        s.passive('C_Polarized','470u / 16V',x+25,172,'VMOTOR_6V','GND')
        s.passive('R','2.49k 1%',x-40,225,'CURRENT_'+side,'GND')
        s.cap('10n',x+25,225,'CURRENT_'+side)
        s.passive('R','10k',x+70,225,'+3V3_PER','FAULT_'+side+'_N')
        s.conn('FIT0450 MOTOR '+side,x+70,172,[pre+'_OUT1',pre+'_OUT2'])
    s.text('PH/EN mode: PMODE=GND; IMODE=GND fixed off-time, auto-retry.\nCurrent limit: 3.3V / 2 = 1.65V; Itrip = 1.65 / (2490 * 455u) = 1.46A nominal per motor.\nInitial limit must be tested under load. 6A headline rating is NOT continuous board capability.\nExposed pad + thermal vias required. Footprint land pattern must be checked against PWP drawing.',15,255,1.2)

    s=Sheet('04_Safety_Encoder','04 / Hardware re-arm latch, encoder translation and current ADC',5);sheets.append(s)
    s.conn('NC EMERGENCY STOP LOOP',45,42,['RUN_REQUEST','SAFE_CLEAR_N'])
    s.passive('R','10k',110,42,'SAFE_CLEAR_N','GND')
    s.place('Robot_V1:SN74LVC1G74DCU',ref('U'),'SN74LVC1G74DCUR',205,45,{'1':'ARM_PULSE','2':'+3V3_PER','3':None,'4':'GND','5':'MOTOR_ENABLE','6':'SAFE_CLEAR_N','7':'+3V3_PER','8':'+3V3_PER'},'Package_SO:VSSOP-8_2.3x2mm_P0.5mm')
    s.passive('R','10k',300,42,'MOTOR_ENABLE','GND');s.cap('100n',365,42,'+3V3_PER')
    s.text('RUN_REQUEST defaults low: clears latch during reset or software timeout.\nOpening NC loop clears latch in hardware; broken wire also disables motors.\nRelease does not re-enable: requires a NEW rising ARM_PULSE.\nDisable means outputs Hi-Z (coast); validate stopping distance. No independent watchdog yet.',15,78,1.25)
    # Quad encoder translator, powered separately from 5V encoders.
    buf=ref('U')
    enc=[('L','A',1,{'1':'GND','2':'ENC_L_A_5V','3':'ENC_L_A'}),('L','B',2,{'4':'GND','5':'ENC_L_B_5V','6':'ENC_L_B'}),('R','A',3,{'10':'GND','9':'ENC_R_A_5V','8':'ENC_R_A'}),('R','B',4,{'13':'GND','12':'ENC_R_B_5V','11':'ENC_R_B'})]
    for i,(side,ch,unit,nets) in enumerate(enc):s.place('74xx:74LVC125',buf,'SN74LVC125APWR',55+i*95,130,nets,'Package_SO:TSSOP-14_4.4x5mm_P0.65mm',unit=unit)
    s.place('74xx:74LVC125',buf,'SN74LVC125APWR',360,200,{'14':'+3V3_PER','7':'GND'},'Package_SO:TSSOP-14_4.4x5mm_P0.65mm',unit=5)
    s.conn('FIT0450 ENCODER L',40,185,['+5V_SYS','GND','ENC_L_A_5V','ENC_L_B_5V'])
    s.conn('FIT0450 ENCODER R',130,185,['+5V_SYS','GND','ENC_R_A_5V','ENC_R_B_5V'])
    for i,net in enumerate(['ENC_L_A_5V','ENC_L_B_5V','ENC_R_A_5V','ENC_R_B_5V']):
        s.passive('R','10k OPTIONAL PULLUP',40+i*95,233,'+5V_SYS',net,dnp=True)
    s.text('Encoder connector is carrier harness order, NOT assumed motor cable order.\nMeasure 5V output waveform. Fit pullups only if required by actual encoder output circuit.',15,267,1.1)
    s.cap('100n',265,200,'+3V3_PER')

    s=Sheet('05_Sensors','05 / I2C UART bridge, dual UWB and modular camera/ToF interfaces',6);sheets.append(s)
    u=ref('U');lid='Interface_UART:SC16IS752IPW'
    # Exact names are read from installed symbol; mappings below use pin numbers from official part.
    # Dump once in tool output for independent review.
    mapping={'1':None,'2':'GND','3':'UWB_A_TX','4':'UWB_A_RX','5':'BRIDGE_RESET_N','6':'XTAL1','7':'XTAL2','8':'+3V3_PER','9':'+3V3_PER','10':'GND','11':'GND','12':None,'13':'I2C_SCL','14':'I2C_SDA','15':None,'16':'GND','17':None,'18':'TOF_A_SHUT_CTL','19':'TOF_B_SHUT_CTL','20':'CAM_RESET_N','21':'CAM_PWDN','22':'GND','23':'UWB_B_TX','24':'UWB_B_RX','25':'FAULT_L_N','26':'FAULT_R_N','27':'UWB_RST_A_CTL','28':'UWB_RST_B_CTL'}
    s.place(lid,u,'SC16IS752IPW',85,77,mapping)
    s.passive('Crystal','1.8432MHz CL per crystal',205,44,'XTAL1','XTAL2')
    s.cap('22p / tune to CL',160,90,'XTAL1');s.cap('33p / tune to CL',235,90,'XTAL2')
    s.passive('R','10k',305,44,'+3V3_PER','BRIDGE_RESET_N');s.cap('100n',370,44,'BRIDGE_RESET_N')
    s.cap('100n',305,90,'+3V3_PER');s.cap('4.7u',370,90,'+3V3_PER')
    s.text('SC16IS752: I2C mode pin9 HIGH; A0=A1=GND => 7-bit address 0x4D.\n115200 baud at 1.8432MHz / 16; poll FIFOs frequently (64 bytes/channel).\n8 GPIO replace TCA9535: XSHUT x2, camera control x2, fault input x2, UWB reset x2.\nI2C bandwidth is shared: UWB report rate initially 10Hz, not full serial saturation.',15,137,1.2)
    s.conn('UWB A / CUSTOM ADAPTER',50,195,['+3V3_PER','GND','UWB_A_TX','UWB_A_RX','UWB_A_RESET_N',None])
    s.conn('UWB B / CUSTOM ADAPTER',155,195,['+3V3_PER','GND','UWB_B_TX','UWB_B_RX','UWB_B_RESET_N',None])
    for side,x in [('A',255),('B',355)]:
        s.place('Transistor_FET:2N7002',ref('Q'),'2N7002',x,197,{'1':'UWB_RST_'+side+'_CTL','2':'GND','3':'UWB_'+side+'_RESET_N'})
        s.passive('R','100k',x,229,'UWB_RST_'+side+'_CTL','GND')
    s.text('UWB headers: MCU/bridge TX -> module RX; bridge RX <- module TX.\nReset is open-drain, active low. 3V3 supply/pinout/current MUST match selected adapter.\nDo not plug a bare MaUWB module directly into this harness without its adapter.',15,247,1.2)

    s=Sheet('06_Camera_ADC','06 / Removable camera, ToF and analog telemetry',7);sheets.append(s)
    cam=['+3V3_PER','GND','CAM_D0','CAM_D1','CAM_D2','CAM_D3','CAM_D4','CAM_D5','CAM_D6','CAM_D7','CAM_PCLK','CAM_VSYNC','CAM_HREF','CAM_XCLK','I2C_SDA','I2C_SCL','CAM_RESET_N','CAM_PWDN','GND','GND']
    s.conn('CAMERA ADAPTER / DVP / NOT RAW FPC',70,65,cam)
    s.text('Custom 20-pin carrier interface, short cable, power off to detach.\nAdapter must provide all OV2640 sensor rails and correct DVP levels.\nDo NOT substitute a bare 24-pin camera FPC using pin-count alone.\nSCCB shares I2C (OV2640 7-bit 0x30); coordinate bus ownership in firmware.',15,145,1.2)
    s.conn('TOF FRONT / 3V3 LOGIC',205,47,['+3V3_PER','GND','I2C_SDA','I2C_SCL','TOF_A_XSHUT',None])
    s.conn('TOF SPARE / 3V3 LOGIC',320,47,['+3V3_PER','GND','I2C_SDA','I2C_SCL','TOF_B_XSHUT',None])
    for side,x in [('A',185),('B',255)]:
        s.place('Transistor_FET:2N7002',ref('Q'),'2N7002',x,100,{'1':'TOF_'+side+'_SHUT_CTL','2':'GND','3':'TOF_'+side+'_XSHUT'})
        s.passive('R','100k',x,133,'+3V3_PER','TOF_'+side+'_SHUT_CTL')
    s.passive('R','10k',320,108,'+3V3_PER','CAM_RESET_N');s.passive('R','10k',380,108,'CAM_PWDN','GND')
    s.text('ToF address 0x29: re-address one at a time. Gate HIGH holds XSHUT LOW.\nMOSFET releases XSHUT to breakout 2.8V pullup (no 3.3V drive).\nPullups on gates hold both ToF sensors in shutdown during boot.',165,158,1.1)
    s.place('Analog_ADC:ADS1015IDGS',ref('U'),'ADS1015IDGSR',80,220,{'1':'GND','2':None,'3':'GND','4':'VBAT_SENSE','5':'CURRENT_L_ADC','6':'CURRENT_R_ADC','7':'GND','8':'+3V3_PER','9':'I2C_SDA','10':'I2C_SCL'})
    s.passive('R','100k 1%',185,195,'BAT_SW','VBAT_SENSE');s.passive('R','33k 1%',250,195,'VBAT_SENSE','GND');s.cap('100n',315,195,'VBAT_SENSE')
    s.passive('R','10k 1%',185,230,'+3V3_PER','VREF_LIMIT');s.passive('R','10k 1%',250,230,'VREF_LIMIT','GND');s.cap('100n',315,230,'VREF_LIMIT');s.cap('100n',380,195,'+3V3_PER')
    s.text('ADS1015 address 0x48; AIN0=VBAT, AIN1=left current, AIN2=right current.\nVBAT ratio 33/133: 8.4V -> 2.08V before input diode drop; report protected bus voltage.\nADC cannot replace fast hardware current regulation or battery pack protection.',15,266,1.1)
    s=Sheet('07_Analog_Test','07 / Current monitor conditioning and bring-up test points',8);sheets.append(s)
    s.text('CURRENT SENSE FILTERS / preserve fast DRV8874 regulation path',15,15,1.8)
    for side,y in [('L',65),('R',140)]:
        s.passive('R','1k',70,y,'CURRENT_'+side,'CURRENT_'+side+'_ADC')
        s.cap('100n',155,y,'CURRENT_'+side+'_ADC')
        # BAT54S: pin1 lower anode, pin2 upper cathode, pin3 series junction.
        s.place('Diode:BAT54S',ref('D'),'BAT54S',255,y,{'1':'GND','2':'+3V3_PER','3':'CURRENT_'+side+'_ADC'})
    s.text('1k + 100n is telemetry filtering, not the motor current loop.\nBAT54S clamps are transient protection; never use continuous overdrive as normal operation.\nConfigure ADC single-ended range +/-4.096V; input pins must remain inside supply limits.',15,184,1.3)
    for i,net in enumerate(['BAT_SW','VMOTOR_6V','+5V_SYS','+3V3_PER','MOTOR_ENABLE','GND']):
        s.place('Connector:TestPoint',ref('TP'),net,35+i*64,229,{'1':net},'TestPoint:TestPoint_Pad_D2.0mm')
    for s in sheets:s.save()
    # Root hierarchy and clear engineering status.
    nodes=[]
    for i,s in enumerate(sheets):
        x=20+(i%2)*140;y=70+(i//2)*42
        nodes.append(f'(sheet (at {x} {y}) (size 115 26) (fields_autoplaced yes) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0)) (uuid "{sheet_ids[s.name]}") (property "Sheetname" {q(s.name.replace("_"," "))} (at {x} {y-1.27} 0) (effects (font (size 1.27 1.27)) (justify left bottom))) (property "Sheetfile" {q(s.name+".kicad_sch")} (at {x} {y+27.27} 0) (effects (font (size 1.27 1.27)) (justify left top))) (instances (project "{PROJECT}" (path "/{ROOTID}" (page "{s.page}")))))')
    root=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{ROOTID}") (paper "A3") (title_block (title "Robot V1 - Modular ESP32-S3 controller") (date "2026-10-02") (rev "0.1-DRAFT") (comment 1 "ENGINEERING DRAFT - NOT RELEASED FOR FABRICATION")) (lib_symbols)'
    for txt,x,y,size in [('ROBOT V1 / CIRCUIT DESIGN DRAFT',20,20,3),('3 identical cars | FIT0450 x2 | F970 | single DVP camera | dual UART UWB | ToF',20,30,1.6),('Status: editable schematic, not a tested or fabrication-ready design.\nOpen items: converter/adapter SKUs, connector footprints, DevKit dimensions, thermal/current tests.\nHardware emergency latch included. Independent watchdog / hardware battery cutoff not included.',20,42,1.4)]:
        nodes.append(f'(text {q(txt)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{uid(txt)}"))')
    note='Implementation change: SC16IS752 replaces TCA9535 and frees the two UWB UART pin pairs.\nKeep camera capture and wheel control on ESP32-S3; process AprilTag on PC.\nSee review/Design_review.html, GPIO.csv, Connections.csv and BOM_draft.csv before buying full quantities.'
    nodes.append(f'(text {q(note)} (at 20 243 0) (effects (font (size 1.3 1.3)) (justify left top)) (uuid "{uid("root-note")}"))')
    (ROOT/(PROJECT+'.kicad_sch')).write_text(root+'\n'+'\n'.join(nodes)+f'\n(sheet_instances (path "/" (page "1"))) (embedded_fonts no))',encoding='utf-8')
    (ROOT/(PROJECT+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':PROJECT+'.kicad_pro','version':1},'net_settings':{'classes':[{'name':'Default','clearance':0.2,'track_width':0.25,'via_diameter':0.6,'via_drill':0.3,'microvia_diameter':0.3,'microvia_drill':0.1,'diff_pair_gap':0.25,'diff_pair_width':0.2,'diff_pair_via_gap':0.25}]},'schematic':{'drawing':{'default_text_size':50.0}}},indent=2),encoding='utf-8')
    # Exact custom symbols available for editing via project library.
    (ROOT/'Robot_V1.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(sx([a[0],k.split(':')[1],*a[2:]]) for k,a in used.items() if k.startswith('Robot_V1:'))+'\n)',encoding='utf-8')
    (ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Robot_V1") (type "KiCad") (uri "${KIPRJMOD}/Robot_V1.kicad_sym") (options "") (descr "Project symbols checked against datasheets")))',encoding='utf-8')
    for fn,head,rows in [('BOM_draft.csv',['Reference','Value','Footprint','Sheet','Assembly','Notes'],BOM),('Connections.csv',['Sheet','Reference','Pin','PinName','Net'],CONNECTIONS)]:
        if fn=='BOM_draft.csv':rows=[r for r in rows if not r[0].startswith('#')]
        with (ROOT/fn).open('w',newline='',encoding='utf-8-sig') as f:w=csv.writer(f);w.writerow(head);w.writerows(rows)
    print(f'Generated {len(sheets)+1} sheets; {len(BOM)} references; {len(CONNECTIONS)} pin/net assignments.')
    for libid in ['Interface_UART:SC16IS752IPW','Analog_ADC:ADS1015IDGS','74xx:74LVC125']:
        print(libid,[(one(p,'number')[1],one(p,'name')[1]) for sub in children(sym(libid),'symbol') for p in children(sub,'pin')])

if __name__=='__main__':build()
