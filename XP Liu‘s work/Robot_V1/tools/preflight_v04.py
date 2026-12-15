"""Bounded pre-fabrication analysis, not a digital twin or hardware certification.
Run with Python + numpy/scipy/matplotlib. Native CAD is read-only.
"""
from pathlib import Path
import sys,json,csv,hashlib,itertools,math
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tmp/preflight-libs'))
import numpy as np
from scipy import signal
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=ROOT/'Robot_V1/v0.4';O=R/'review/preflight';O.mkdir(exist_ok=True)
import xml.etree.ElementTree as ET
xml=ET.parse(R/'review/Netlist.xml');comp={c.get('ref'):c for c in xml.findall('./components/comp')}
nets={(n.get('ref'),n.get('pin')):net.get('name') for net in xml.findall('./nets/net') for n in net.findall('node')}
def value(ref):
 s=comp[ref].findtext('value').split()[0];return float(s[:-1])*{'u':1e-6,'n':1e-9,'k':1e3}[s[-1]] if s[-1] in 'unk' else float(s)
for u in ['U2','U3']:
 assert nets[u,'7']=='GND' and nets[u,'16']=='GND'
for ref in ['C8','C13']:assert value(ref)==470e-6 and nets[ref,'1']=='VMOTOR_6V'
assert value('R1')==2200 and value('R2')==2200
native={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in R.glob('*.kicad_*') if p.suffix!='.kicad_prl'}
def csvwrite(name,rows):
 with (O/(name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def save(name):plt.tight_layout();plt.savefig(O/(name+'.png'),dpi=160);plt.savefig(O/(name+'.pdf'));plt.close()
# 1. Impedance sensitivity: ideal source + lead R/L + capacitor ESR/C.
# No converter feedback model. Module-internal capacitance is deliberately not invented.
t=np.linspace(0,.003,6001);rows=[];examples=[]
for cap,Rw,Lw,esr,step in itertools.product([12.8e-6,47e-6,220e-6,470e-6],[.02,.1,.3],[.1e-6,1e-6],[.01,.1],[.6,.9]):
 A=[[-(Rw+esr)/Lw,-1/Lw],[1/cap,0]];B=[[esr/Lw],[-1/cap]];C=[[esr,1]];D=[[-esr]]
 _,dv=signal.step(signal.StateSpace(A,B,C,D),T=t);dv=dv*step
 baseline=3.2-.3*Rw # specified low output, assumed 0.3A pre-step, extra series impedance
 v=baseline+dv;fall=3.08*1.02;rise=fall*1.015
 rows.append(dict(C_uF=cap*1e6,R_path_ohm=Rw,L_path_uH=Lw*1e6,ESR_ohm=esr,load_step_A=step,V_source=3.2,initial_load_A=.3,min_rail_V=float(min(v)),fall_threshold_exceeded=bool(min(v)<fall),time_below_fall_us=float(np.count_nonzero(v<fall)*(t[1]-t[0])*1e6),steady_rail_V=3.2-(.3+step)*Rw))
 assert abs(dv[0]+step*esr)<1e-9
 if Rw==.1 and Lw==1e-6 and esr==.1 and step==.9:examples.append((cap,v))
csvwrite('Power_Impedance_Sweep',rows)
plt.figure(figsize=(9,4.8))
for cap,v in examples:plt.plot(t*1000,v,label=f'C = {cap*1e6:g} uF')
plt.axhline(fall,color='r',ls='--',label='Worst falling threshold 3.1416 V');plt.axhline(rise,color='orange',ls=':',label='Worst release threshold 3.1887 V')
plt.ylim(2.7,3.4);plt.xlim(0,1);plt.xlabel('Time after 0.9 A load step (ms)');plt.ylabel('Load voltage (V)');plt.title('Sensitivity example: assumed R=0.1 ohm, L=1 uH, ESR=0.1 ohm');plt.legend(fontsize=8);plt.grid(alpha=.25);save('Power_Sensitivity')
power_summary={'scenarios':len(rows),'scenarios_crossing_worst_falling_threshold':sum(a['fall_threshold_exceeded'] for a in rows),'release_margin_at_3p2_mV':(3.2-rise)*1000,'fall_margin_at_3p2_mV':(3.2-fall)*1000,'fall_margin_with_25mV_ripple_trough_mV':(3.2-.025-fall)*1000,'scope':'Crossing is a screening flag, not proof reset asserts: supervisor glitch filter and converter dynamics are not modeled. Scenario counts are not failure probabilities.'}
# A source-limited interval gives a transparent charge-deficit requirement, independent of loop claims.
charge=[]
for di,us in itertools.product([.3,.6,.9],[10,50,100,500]):
 charge.append(dict(step_A=di,response_gap_us=us,C_required_for_50mV_uF=di*us/.05,assumption='No incremental source current during interval; ESR loss excluded'))
csvwrite('Charge_Deficit_Bounds',charge)
# 2. Battery constant-power operating point. 33.45 W is prior planning envelope, not measured.
battery=[]
for vb,rd,power in itertools.product([6.4,7.0,7.4,8.4],[.05,.1,.2,.3],[10,20,33.45]):
 e=vb-.51;disc=e*e-4*rd*power
 v=(e+math.sqrt(disc))/2 if disc>=0 else None
 battery.append(dict(pack_open_V=vb,total_series_R_ohm=rd,diode_drop_V=.51,downstream_power_W=power,BAT_SW_V=v,input_A=power/v if v else None,modules_input_ge_6V=bool(v and v>=6),scope='Assumed constant-power load before converter dropout; below 6V is outside DFR0753/DFR0946 specification, not a valid regulated prediction'))
csvwrite('Battery_Dropout_Sweep',battery)
# 3. Fixed off-time bridge, prescribed EMF winding model, stiff 6V bus.
# R = 6/2.8 is an approximate inference from catalog stall data, not a measured winding value.
# Datasheet tOFF is typical 25us; delay includes sense+deglitch typical 2.2us.
IT=[3.2/(value('R5')*1.01*450e-6*1.06),3.3/(value('R5')*450e-6),3.4/(value('R5')*.99*450e-6*.94)]
def motor(L,trip,mode,dt=.25e-6,Rm=6/2.8):
 tm=np.arange(0,.008,dt);i=0.;off=0.;over=0.;lastcmd=1;tr=[];peak=0;energy=0;sum2=0;sumI=0;nlate=0
 for idx,tt in enumerate(tm):
  emf=0 if mode=='stall' else 5.6
  cmd=1 if tt<.004 or mode=='stall' else (-1 if mode=='reverse' else 0)
  if cmd!=lastcmd:off=0.;over=0.;lastcmd=cmd
  if off>0:
   drive=0;off-=dt
   if off<=0 and cmd*i>trip:off=25e-6
  else:
   drive=cmd
   # Current mirror sees forward drive current, not arbitrary generating/brake current.
   if drive*i>trip:over+=dt
   else:over=0
   if over>=2.2e-6:drive=0;off=25e-6;over=0
  u=6*drive;rr=Rm+.2;i_ss=(u-emf)/rr;i=i_ss+(i-i_ss)*math.exp(-rr*dt/L)
  peak=max(peak,abs(i));energy+=max(0,-u*i)*dt
  if tt>.006:sum2+=i*i;sumI+=i;nlate+=1
  if idx%20==0:tr.append((tt,i,u,emf))
 return dict(peak_A=peak,late_average_A=sumI/nlate,late_rms_A=math.sqrt(sum2/nlate),energy_returned_to_ideal_bus_mJ=energy*1000),np.array(tr)
mr=[];selected=[]
for L,trip,mode in itertools.product([.1e-3,.5e-3,2e-3],IT,['stall','brake','reverse']):
 d,a=motor(L,trip,mode);mr.append(dict(L_mH=L*1000,ITRIP_A=trip,case=mode,**d))
 if L==.5e-3 and trip==IT[1]:selected.append((mode,a));csvwrite('Motor_'+mode,[dict(time_s=t,current_A=i,bridge_voltage_V=u,prescribed_back_EMF_V=e) for t,i,u,e in a])
csvwrite('Motor_Sweep',mr)
a,_=motor(.5e-3,IT[1],'stall',dt=.25e-6);b,_=motor(.5e-3,IT[1],'stall',dt=.125e-6)
conv=[a['late_rms_A'],b['late_rms_A']]
assert abs(conv[0]-conv[1])<.03,'Motor timestep convergence'
plt.figure(figsize=(9,4.5))
for name,a in selected:plt.plot(a[:,0]*1000,a[:,1],label=name)
plt.axhline(IT[1],ls='--',color='gray');plt.axhline(-IT[1],ls='--',color='gray');plt.legend();plt.xlabel('Time (ms)');plt.ylabel('Winding current (A)');plt.title('Prescribed-EMF scenarios; 6 V stiff bus, L=0.5 mH; no mechanical model');plt.grid(alpha=.25);save('Motor_Transient')
# 4. Energy ceiling: shared C8+C13, no absorption by regulator/load, ideal transfer.
# This is an energy upper bound, not a prediction that every brake mode regenerates all chassis energy.
cap=value('C8')+value('C13');regen=[]
for cf,E in itertools.product([.8,1,1.2],[.001,.005,.01,.02,.05,.1]):
 cval=cap*cf;regen.append(dict(C_uF=cval*1e6,returned_energy_J=E,initial_bus_V=6,final_bus_V=math.sqrt(36+2*E/cval),scope='All stated energy transferred to bulk caps; no sink, no ESR or losses'))
csvwrite('Regeneration_Energy_Bounds',regen)
fig,ax=plt.subplots(figsize=(8,4.5));en=np.linspace(0,.1,500)
for cf in [.8,1,1.2]:ax.plot(en*1000,np.sqrt(36+2*en/(cap*cf)),label=f'{cap*cf*1e6:.0f} uF')
ax.axhline(7.5,ls=':',color='orange',label='Motor operating upper limit, not cap limit');ax.axhline(16,ls='--',color='r',label='Cap rating, no design margin');ax.set(xlabel='Energy reaching bus capacitors (mJ)',ylabel='Bus voltage (V)',title='Energy bound only: initial 6 V, no absorbing source');ax.legend(fontsize=8);ax.grid(alpha=.25);save('Regeneration_Bound')
# 5. Thermal feasibility envelopes; no board theta-JA is assigned without a solved/measured model.
thermal=[]
for current,vf,theta,ambient in itertools.product([1,2,3,4,5.31],[.35,.51,.65],[25,40,60,75],[25,40]):
 p=current*vf;tj=ambient+p*theta;thermal.append(dict(device='D1',current_A=current,VF_V=vf,theta_JA_assumed_C_W=theta,ambient_C=ambient,loss_W=p,junction_estimate_C=tj,under_125C_target=tj<=125))
csvwrite('Diode_Thermal_Sensitivity',thermal)
plt.figure(figsize=(8,4.5));ii=np.linspace(0,5.5,100)
for th in [25,40,60,75]:plt.plot(ii,40+ii*.51*th,label=f'Assumed thetaJA {th} C/W')
plt.axhline(125,color='r',ls='--',label='Design target 125 C');plt.xlabel('Continuous board input current (A)');plt.ylabel('Estimated junction temperature (C)');plt.title('D1 screening: ambient 40 C, VF=0.51 V; actual thermal resistance unknown');plt.legend(fontsize=8);plt.grid(alpha=.25);save('Diode_Thermal')
drv=[]
for rms,ron,theta in itertools.product([1,1.56,1.727],[.2,.4,.6],[30,50,75]):
 drv.append(dict(Irms_A=rms,Rbridge_assumed_ohm=ron,thetaJA_assumed_C_W=theta,conduction_W=rms*rms*ron,Tj_at_40C_without_switching_C=40+rms*rms*ron*theta))
csvwrite('Driver_Thermal_Sensitivity',drv)
# 6. I2C lumped RC, possible additional breakout pullups explicitly assumed.
i2c=[]
for extra,Cpf in itertools.product([None,10000,4700,2200],[50,100,200,400]):
 rp=1/(1/value('R1')+(0 if extra is None else 2/extra));tr=.8473*rp*Cpf*1e-12;isink=(3.4-.4)/rp
 i2c.append(dict(each_of_two_breakout_pullups_ohm=extra,R_effective_ohm=rp,Cbus_pF=Cpf,rise_ns=tr*1e9,sink_at_3p4V_0p4VOL_mA=isink*1000,fast_400k_rise_pass=tr<=300e-9,standard_100k_rise_pass=tr<=1e-6,nominal_3mA_sink_pass=isink<=.003,scope='Breakout values/cable C unknown; level-shifter segments are not independently modeled'))
csvwrite('I2C_Sweep',i2c)
# 7. Interface supply sequence topology, not extrapolation of IC behavior below valid VDD.
seq=[]
for main,other in itertools.product([False,True],repeat=2):
 seq.append(dict(interface='UWB',main_on=main,peripheral_on=other,status='QUALIFY_LEVELS' if main and other else 'NO_POWER' if not main and not other else 'UNSUPPORTED_DIRECT_UART',basis='JP4 isolates power only; native UART connections remain direct'))
 seq.append(dict(interface='Camera',main_on=main,peripheral_on=other,status='VALID_RAIL_PATH' if main and other else 'OFF_ISOLATION_TOPOLOGY',basis='TMUX on each power domain; up to 2uA specified off leakage; intermediate ramps not certified'))
csvwrite('Supply_Sequences',seq)
# 8. Proposed firmware reference state machine: safety properties, not production firmware verification.
events=['start_fresh','start_stale','stop','fault','reset','timeout','healthy'];count=0
for evs in itertools.product(events,repeat=6):
 run=False;fault=False
 for ev in evs:
  before=run
  if ev in ['stop','reset','timeout']:run=False
  elif ev=='fault':fault=True;run=False
  elif ev=='healthy':fault=False
  elif ev=='start_fresh' and not fault:run=True
  assert not(run and fault)
  if not before and run:assert ev=='start_fresh'
  if ev in ['stop','reset','timeout','fault']:assert not run
 count+=1
summary={'scope':'Analytical/sensitivity/hybrid models. NOT a complete robot or validated converter, RF, firmware, or thermal digital twin. No native CAD changes.', 'native_hashes':native,'netlist_sha256':hashlib.sha256((R/'review/Netlist.xml').read_bytes()).hexdigest(),'correction':'IMODE pin7=GND is fixed off-time with auto retry, supports 100% duty current regulation. Earlier cycle-by-cycle/nFAULT documentation was incorrect.','power':power_summary,'battery_scenarios':len(battery),'motor_scenarios':len(mr),'motor_thresholds_A':IT,'motor_step_convergence_rms_A':conv, 'motor_timestep_check':'Passed RMS difference <0.03 A at dt=0.25us vs 0.125us','motor_scope':'Prescribed back EMF; does not predict chassis speed/torque; cannot establish brake-mode reverse-current protection.','energy_to_raise_6V_to_7p5V_at_minC_mJ':.5*cap*.8*(7.5**2-6**2)*1000,'energy_to_raise_6V_to_16V_at_minC_mJ':.5*cap*.8*(16**2-6**2)*1000,'diode_thermal_cases':len(thermal),'required_D1_theta_at_5p31A_VF0p51_Ta40_Tj125_C_W':85/(5.31*.51),'I2C_cases':len(i2c),'firmware_reference_sequences':count,'firmware_scope':'Reference contract only; no robot firmware exists here; no claim actual MCU behavior tested.','release_recommendation':'HOLD unconditional release. Manufacturing files pass CAD checks, but UWB voltage specification conflict, power/ramp uncertainty and thermal/current envelope remain open. TA may review this as an engineering prototype with explicit limits.'}
(O/'Summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for p,h in native.items():assert hashlib.sha256((R/p).read_bytes()).hexdigest()==h
print(json.dumps(summary,indent=2))
