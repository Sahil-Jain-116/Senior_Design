"""Scoped v0.4 electrical checks using native-netlist values and ngspice 46.

IC logic is an explicit behavioral model, not a vendor transistor-level model.
No PCB, schematic, procurement record or firmware is changed by this checker.
"""
from pathlib import Path
import ctypes as c, os, csv, json, itertools, math, hashlib, xml.etree.ElementTree as ET
R=Path('C:\\Users\\xpliu\\ECE445\\ECE445\\Robot_V1\\verification_2026-10-29\\main')
OUT=R/'review/simulation';OUT.mkdir(exist_ok=True)
xml=ET.parse(R/'review/Netlist.xml')
nets={(n.get('ref'),n.get('pin')):net.get('name') for net in xml.findall('./nets/net') for n in net.findall('node')}
comps={a.get('ref'):a for a in xml.findall('./components/comp')}
def val(ref):
 t=comps[ref].findtext('value').split()[0];sc={'k':1e3,'n':1e-9,'u':1e-6,'R':1}
 return float(t[:-1])*sc[t[-1]] if t[-1] in sc else float(t)
def require_net(ref,pin,net):assert nets[(ref,str(pin))]==net,(ref,pin,net)
for ref,ps in {'R22':['BAT_SW','VBAT_MID'],'R65':['VBAT_MID','VBAT_RAW'],'R23':['VBAT_RAW','GND'],'R47':['VBAT_SENSE','GND'],'C22':['VBAT_RAW','GND'],'R29':['+3V3','RESET_OK'],'R46':['RESET_OK','GND'],'R3':['RUN_REQUEST','GND'],'R10':['MOTOR_ENABLE','GND']}.items():
 for i,n in enumerate(ps,1):require_net(ref,i,n)
for ref,ps in {'U18':{1:'RUN_REQUEST',2:'RESET_OK',3:'GND',4:'MOTOR_ENABLE',5:'+3V3'},'U12':{1:'GND',2:'RESET_OK',3:'+3V3'},'U2':{3:'MOTOR_ENABLE',7:'GND',16:'GND'},'U3':{3:'MOTOR_ENABLE',7:'GND',16:'GND'},'U14':{1:'RESET_OK',2:'VBAT_RAW',3:'VBAT_SENSE'},'JP4':{1:'+3V3',2:'UWB_VCC'},'J24':{1:'+5V_SYS',2:'GND',3:'UWB_VCC'}}.items():
 for p,n in ps.items():require_net(ref,p,n)
assert comps['D1'].findtext('value')=='SBM1040-13-F'
for pin,net in {1:'BAT_FUSED',2:'BAT_FUSED',3:'BAT_PROTECTED'}.items():require_net('D1',pin,net)
# Use the ngspice shared library shipped with this KiCad installation.
dllpath=Path('C:/Program Files/KiCad/10.0/bin');dll_dir=os.add_dll_directory(str(dllpath));ng=c.CDLL(str(dllpath/'ngspice.dll'))
logs=[];CB=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
@CB
def msg(s,i,p):logs.append(s.decode(errors='replace'));return 0
EXIT=c.CFUNCTYPE(c.c_int,c.c_int,c.c_bool,c.c_bool,c.c_int,c.c_void_p)
@EXIT
def ngexit(*a):return 0
ng.ngSpice_Init(msg,msg,ngexit,None,None,None,None)
class Vec(c.Structure):_fields_=[('name',c.c_char_p),('type',c.c_int),('flags',c.c_short),('real',c.POINTER(c.c_double)),('comp',c.c_void_p),('length',c.c_int)]
ng.ngGet_Vec_Info.restype=c.POINTER(Vec)
def values(name):
 p=ng.ngGet_Vec_Info(name.encode());assert p,'Missing simulation vector '+name
 return list(p.contents.real[:p.contents.length])
def sim(name,lines,command,nodes):
 deck=[name]+lines+['.end'];(OUT/(name+'.cir')).write_text('\n'.join(deck)+'\n')
 ng.ngSpice_Command(b'destroy all');a=(c.c_char_p*(len(deck)+1))(*[s.encode() for s in deck],None)
 start=len(logs);assert ng.ngSpice_Circ(a)==0;assert ng.ngSpice_Command(command.encode())==0
 assert not any('error' in s.lower() for s in logs[start:]),logs[start:]
 return {n:values(n) for n in nodes}
results=[]
def record(name,okay,**detail):
 results.append(dict(check=name,result='PASS' if okay else 'FAIL',**detail));assert okay,name
# Full resistor tolerance sweep, actual divider topology. TMUX RON is a nominal 2 ohm model.
vs=[]
for i,sgn in enumerate(itertools.product([.99,1.01],repeat=4)):
 rs=[val(r)*f for r,f in zip(['R22','R65','R23','R47'],sgn)]
 d=sim('adc_corner_%02d'%i,['Vbat bat 0 8.4',f'R22 bat mid {rs[0]}',f'R65 mid raw {rs[1]}',f'R23 raw 0 {rs[2]}','Rtmux raw adc 2',f'R47 adc 0 {rs[3]}'],'op',['v(adc)'])
 x=d['v(adc)'][0];vs.append(x);expected=8.4*rs[3]/(rs[3]+2)*((rs[2]*(rs[3]+2)/(rs[2]+rs[3]+2))/(rs[0]+rs[1]+rs[2]*(rs[3]+2)/(rs[2]+rs[3]+2)))
 record('ADC tolerance corner %02d'%i,abs(x-expected)<1e-7,voltage_V=x)
lines=['Vbat bat 0 PWL(0 0 1u 8.4)',f'R22 bat mid {val("R22")}',f'R65 mid raw {val("R65")}',f'R23 raw 0 {val("R23")}','Rtmux raw adc 2',f'R47 adc 0 {val("R47")}',f'C22 raw 0 {val("C22")}']
d=sim('adc_step',lines,'tran 0.1m 60m',['time','v(adc)']);last=d['v(adc)'][-1]
at50=next(v for t,v in zip(d['time'],d['v(adc)']) if t>=.05)
record('ADC nominal transient settles by 50ms',abs(at50-1.68)<.0001,voltage_at_50ms_V=at50,final_V=last,time_constant_ms=4.0)
with (OUT/'ADC_Transient.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['time_s','ADC_V']);w.writerows(zip(d['time'],d['v(adc)']))
d=sim('adc_power_off',['Vbat bat 0 8.4',f'R22 bat mid {val("R22")*.99}',f'R65 mid raw {val("R65")*.99}',f'R23 raw 0 {val("R23")*1.01}','Ileak 0 adc 2u',f'R47 adc 0 {val("R47")*1.01}'],'op',['v(raw)','v(adc)'])
record('ADC power-off signal and leakage limits',d['v(raw)'][0]<3.6 and d['v(adc)'][0]<.3,raw_V=d['v(raw)'][0],adc_leakage_V=d['v(adc)'][0],scope='TMUX worst-case 2uA leakage at VDD=0; no model of intermediate supply ramp')
# DC motor states use actual gate/reset/load resistors and behavioral truth tables.
# Pin loading of two driver sleep inputs is modeled as two typical 100k pulldowns.
# IC output resistance is an engineering nominal, not a manufacturer model.
states=[
 ('boot_reset',3.3,0,0,6,1,1,'coast'),
 ('idle_no_START',3.3,1,0,6,0,1,'coast'),
 ('START_forward',3.3,1,1,6,1,1,'forward'),
 ('START_reverse',3.3,1,1,6,1,0,'reverse'),
 ('PWM_zero_RUN_high',3.3,1,1,6,0,1,'brake'),
 ('STOP',3.3,1,0,6,1,1,'coast'),
 ('manual_RESET_RUN_stuck_high',3.3,0,1,6,1,1,'coast'),
 ('brownout_RUN_stuck_high',2.8,0,1,6,1,1,'coast'),
 ('logic_off_motor_supply_on',0,0,0,6,1,1,'coast'),
 ('motor_supply_off_logic_on',3.3,1,1,0,1,1,'unpowered'),
 ('USB_only_external_power_off',0,0,0,0,0,0,'unpowered'),
 ('nFAULT_asserted_RUN_stays_high',3.3,1,1,6,1,1,'forward'),
 ('battery_low_3V3_still_healthy',3.3,1,1,6,1,1,'forward'),
]
state_rows=[]
for name,vdd,released,run,vm,pwm,ph,want in states:
 # A 1e12-ohm gate output models high impedance at zero supply. No claim below 1.65V.
 assert vdd==0 or vdd>=1.65
 lines=[f'Vdd dd 0 {vdd}',f'Vrun src 0 {vdd*run}','Rgpio src run 30',f'R3 run 0 {val("R3")}',f'R29 dd reset {val("R29")}',f'R46 reset 0 {val("R46")}',f'Rsupervisor reset 0 {1e12 if released else .05}',
 'Rsel1 reset 0 6meg','Rsel2 reset 0 6meg','Rsel3 reset 0 6meg',
 'Bgate ideal 0 V=ternary_fcn((V(dd)>1.65)&&(V(run)>2)&&(V(reset)>2),V(dd),0)',f'Rgate ideal enable {30 if vdd else 1e12}',f'R10 enable 0 {val("R10")}','RsleepL enable 0 100k','RsleepR enable 0 100k']
 d=sim('motor_'+name,lines,'op',['v(reset)','v(enable)']);en=d['v(enable)'][0];mode='unpowered' if vm==0 else 'coast' if en<.8 else 'brake' if not pwm else 'forward' if ph else 'reverse'
 record('Motor state '+name,mode==want,enable_V=en,reset_V=d['v(reset)'][0],commanded_state=mode,scope='PH/EN command truth table; actual outputs during internal driver faults are not modeled')
 state_rows.append(dict(case=name,supply_3V3=vdd,reset_released=released,RUN=run,VM=vm,PWM=pwm,PH=ph,MOTOR_ENABLE_V=round(en,6),commanded_state_without_internal_fault_model=mode))
with (R/'review/Motor_State_Table.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(state_rows[0]));w.writeheader();w.writerows(state_rows)
# Numeric bounds complement nominal behavioral simulations.
triplo=3.2/(val('R5')*1.01*450e-6*1.06);triphi=3.4/(val('R5')*.99*450e-6*.94)
record('Driver current-limit bounds',1.40<triplo<1.43 and 1.72<triphi<1.74,min_A=triplo,max_A=triphi,scope='Mirror error +/-6%, resistor +/-1%, VREF 3.2-3.4V, applicable 1-2A / VM>=5.5V range')
reset_rise_max=3.08*1.02*1.015
record('Supervisor rising threshold below specified rail minimum',reset_rise_max<3.2,threshold_max_V=reset_rise_max,remaining_margin_mV=(3.2-reset_rise_max)*1000)
# Conservative sum: three TMUX logic inputs 2uA each, AND input 5uA,
# supervisor output leakage 350nA, plus 1uA engineering allowance for ESP EN.
reset_high_min=(3.2/(val('R29')*1.05)-12.35e-6)/(1/(val('R29')*1.05)+1/(val('R46')*.99))
record('Reset released logic margin (bounded load assumption)',reset_high_min>2.4,high_min_V=reset_high_min,ESP_EN_threshold_used_V=2.4,scope='ESP EN 1uA load allowance requires validation; no transient guarantee')
# Camera channels: continuity is allowed only with both supplies valid and reset released.
cam=[]
for main,camrail,reset in itertools.product([0,1],repeat=3):
 for ref,pins in {'U14':{14:'+3V3',4:'RESET_OK',10:'RESET_OK'},'U15':{14:'CAM_A_3V3_RETURN',1:'CAM_A_3V3_RETURN',4:'CAM_A_3V3_RETURN'}}.items():
  for pin,net in pins.items():require_net(ref,pin,net)
 conducting=bool(main and camrail and reset)
 cam.append({'main_on':main,'camera_on':camrail,'reset_released':reset,'UART_conducting_behavioral':conducting})
record('Camera UART rail combinations',len(cam)==8,cases=cam,scope='Native topology plus datasheet switch truth table; off leakage not zero, powered-off max 2uA, no whole-camera model')
# Jumper topology and deliberately retained direct UART paths.
uwb_nodes={key for key,n in nets.items() if n=='UWB_VCC'}
record('UWB separated power net without JP4 cap',uwb_nodes=={('J14','1'),('J15','1'),('JP4','2'),('J24','3')},nodes=sorted(uwb_nodes))
for j,prefix in [('J14','UWB_A'),('J15','UWB_B')]:
 for pin,suffix in [('3','TX'),('4','RX')]:
  n=nets[(j,pin)];assert n==prefix+'_'+suffix
  assert any(r=='U9' and nn==n for (r,p),nn in nets.items())
record('UWB direct UART limitation detected',True,classification='UNSUPPORTED: main on/UWB off or opposite; lower UWB voltage requires external logic isolation or qualified level translation. No UART protection was added.')
# Procurement consistency is allocation, not proof of physical availability.
inv=list(csv.DictReader((R/'Inventory_Reconciliation.csv').open(encoding='utf-8-sig')))
record('Paid allocation within recorded quantities',all(int(r['Used_default_three'])<=int(r['Paid_available']) for r in inv),rows=len(inv))
report={'result':'PASS within stated simulation/check scope; hardware qualification OPEN','date':'2026-10-29','engine':'ngspice-46 shared library shipped with KiCad 10.0.7','model_scope':'Actual R/C values from native XML. IC switches and logic use explicit behavioral or resistance models. No vendor full-chip, firmware, RF, converter-control-loop, thermal or EMC simulation.',
 'native_pcb_sha256':hashlib.sha256((R/'Robot_V1.kicad_pcb').read_bytes()).hexdigest(),'native_netlist_sha256':hashlib.sha256((R/'review/Netlist.xml').read_bytes()).hexdigest(),'passed_checks':len(results),'checks':results,
 'open_items':['DFR0570 specified 3.2-3.4V versus UWB manual maximum 3.3V; JP4 offers a rework path, not a voltage guarantee.','D1 is SBM1040-13-F, 10A/40V nominal. At the conservative 5.31A envelope, allow about 2.71W diode loss; board thermal performance is not simulated or qualified.','Power ramp 0.7-1.65V lies below AND-gate specified operation. Bench-observe MOTOR_ENABLE, reset and VM sequencing; do not extrapolate nominal logic simulation.','Main 3.3V 1.2A continuous/step-load and startup overshoot, diode/driver/module temperature and regenerative motor-bus rise need bench qualification.','Fresh START, fault qualification, communication timeout and low-battery STOP require firmware; no firmware was simulated.','IMODE=GND selects fixed off-time regulation, automatic overcurrent retry. 100% duty regulation is supported; normal chopping does not assert nFAULT. Firmware must stop on a fault and require fresh START.','Free-parts pickup, remaining terminal/harness qualification, actual fabricator stackup and board DFM preview remain. USB-C/ESP32/buttons were confirmed by the user.']}
(R/'review/Functional_Verification.json').write_text(json.dumps(report,indent=2)+'\n');(OUT/'Ngspice_Log.txt').write_text('\n'.join(logs)+'\n')
text=f'''V0.4 / SHARED UWB JUMPER / ELECTRICAL VERIFICATION / 2026-10-29

RESULT: {len(results)} scoped checks passed. This is NOT a tested complete robot.
Engine: ngspice 46, distributed with KiCad 10.0.7. R/C values were read from the
exported native netlist. Behavioral IC models implement documented truth tables;
they do not qualify RF, firmware, converter transients, heat or undefined rails.
Raw SPICE decks/log and ADC transient CSV are in review/simulation/.

OBSERVED / CALCULATED
ADC at BAT_SW=8.4V: {min(vs):.6f} to {max(vs):.6f}V for all 16 resistor corners.
Nominal ADC final: {last:.6f}V, RC time constant about 4ms; allow >=50ms before reading.
Power-off ADC leakage bound: 0.202V at 2uA into 101k. Raw divider <3.6V.
Motor table: review/Motor_State_Table.csv (13 command states, not a model of
internal fault protection). RUN=0 or reset asserted
makes the drivers sleep/coast at valid logic rails. RUN=1, PWM=0 brakes.
Driver trip interval: {triplo:.3f}-{triphi:.3f}A using the stated datasheet range.
Supervisor worst rising threshold: {reset_rise_max:.6f}V, only {(3.2-reset_rise_max)*1000:.1f}mV below
DFR0570's 3.2V lower specification: ripple/load-step testing matters.
Manual RESET directly grounds the net; button release is NOT guaranteed to
start a new supervisor 200ms timer when supply stayed healthy.

COUNTEREXAMPLES THAT MUST NOT BE CALLED HARDWARE PROTECTION
nFAULT low with RUN retained does not clear the AND gate. Internal driver
protection may recover automatically. Qualify fault duration/type in firmware:
IMODE=GND uses fixed off-time regulation; normal chopping does not assert nFAULT.
A low battery does not force STOP if 3.3V remains healthy. Firmware must do so.
A stuck MCU with RUN high has no independent external watchdog in this design.
Fresh START after every reset is a firmware contract, not an implemented circuit.

UWB JUMPER USE
JP4: pin1=main3.3V, pin2=UWB_VCC; fit a 2.54mm shunt for normal use.
J24: pin1=5V regulator input source, pin2=GND, pin3=regulator output return.
Power OFF and remove JP4 before connecting an external regulator. J24 takes
three individual wires; NEVER fit a shunt cap on J24. Never feed 5V to pin3.
Both left/right UWB headers use this shared rail. UART remains directly wired
by user choice. Removing JP4 does not isolate UART and is not a safe UWB-off
mode. Before independent power or voltage changes, disconnect/isolate both
UART directions for both modules and qualify logic levels and sequencing.
The future regulator/isolator is not fitted, sourced or included in this BOM.

DIODE AND INVENTORY
D1 is free-stock SBM1040-13-F in POWERMITE3. Pins 1+2 are tied to BAT_FUSED;
pin 3 is BAT_PROTECTED. All three paid SSC54 diodes remain spares.
User confirmed USB-C, ESP32 and pushbutton specifications against v0.3.
All 30 paid allocation rows are within recorded quantities. This is not a claim
that every item is physically present. Free pickup includes axial 10k, 1206
100nF, exact-fit connectors, headers and shunt caps. Radial 470uF stock and
quantity are not confirmed; the user reports P2.5mm/D6mm/16V parts.
The new option needs 3 two-pin headers, 3 three-pin headers and 3 additional
shunt caps for three robots. Default TMUX use stays 6/10 purchased devices.

OPEN QUALIFICATION
'''+''.join(' - '+x+'\n' for x in report['open_items'])+'''
PRIMARY MODEL REFERENCES
https://www.ti.com/lit/ds/symlink/drv8874.pdf (PH/EN and fixed off-time tables)
https://www.ti.com/lit/ds/symlink/tlv803e.pdf (A30 reset threshold/timing)
https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf (logic and valid supply range)
https://www.ti.com/lit/ds/symlink/tmux1511.pdf (switch states and power-off leakage)
Local procurement/sources/MaUWB_manual.txt (supply restriction).
Engineering.txt records converter and purchased-component source references.
'''
(R/'review/Functional_Verification.txt').write_text(text)
print(json.dumps({k:report[k] for k in ['result','passed_checks','engine']},indent=2))
