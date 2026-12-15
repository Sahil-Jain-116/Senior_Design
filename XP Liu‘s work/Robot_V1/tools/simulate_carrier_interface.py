"""Ngspice sensitivity models for the real carrier topology, with explicit assumptions."""
from pathlib import Path
import ctypes as c, os, json, csv, itertools, xml.etree.ElementTree as ET
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[1]/'verification_2026-10-29'
O=R/'carrier_simulation';O.mkdir(exist_ok=True)
xml=ET.parse(R/'carrier/review/Netlist.xml')
nets={(n.get('ref'),n.get('pin')):net.get('name').lstrip('/') for net in xml.findall('./nets/net') for n in net.findall('node')}
cs={a.get('ref'):a for a in xml.findall('./components/comp')}
def val(ref):
    s=cs[ref].findtext('value').split()[0];scale={'k':1e3,'u':1e-6,'n':1e-9}
    return float(s[:-1])*scale[s[-1]] if s[-1] in scale else float(s)
for ref in ['C3','C4']:
    assert [nets[ref,str(p)] for p in [1,2]]==['V_MODULE','GND']
assert abs(val('C3')-1e-7)<1e-15 and abs(val('C4')-1e-4)<1e-12
for i in [1,2]:assert val('R'+str(i))==2200
dllpath=Path('C:/Program Files/KiCad/10.0/bin');dll_dir=os.add_dll_directory(str(dllpath));ng=c.CDLL(str(dllpath/'ngspice.dll'))
log=[];CB=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
@CB
def msg(s,i,p):log.append(s.decode(errors='replace'));return 0
EXIT=c.CFUNCTYPE(c.c_int,c.c_int,c.c_bool,c.c_bool,c.c_int,c.c_void_p)
@EXIT
def ngexit(*args):return 0
ng.ngSpice_Init(msg,msg,ngexit,None,None,None,None)
class Vec(c.Structure):_fields_=[('name',c.c_char_p),('type',c.c_int),('flags',c.c_short),('real',c.POINTER(c.c_double)),('comp',c.c_void_p),('length',c.c_int)]
ng.ngGet_Vec_Info.restype=c.POINTER(Vec)
def sim(name,lines,cmd,nodes):
    deck=[name]+lines+['.end'];(O/(name+'.cir')).write_text('\n'.join(deck)+'\n')
    ng.ngSpice_Command(b'destroy all');a=(c.c_char_p*(len(deck)+1))(*[s.encode() for s in deck],None)
    start=len(log);assert ng.ngSpice_Circ(a)==0;assert ng.ngSpice_Command(cmd.encode())==0
    assert not any('error' in x.lower() for x in log[start:]),log[start:]
    out={}
    for n in nodes:
        q=ng.ngGet_Vec_Info(n.encode());assert q,n
        out[n]=list(q.contents.real[:q.contents.length])
    return out
def savecsv(name,rows):
    with (O/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
# The converter is an ideal DC source, not a fabricated regulator model.
# The 34-to-150mA pulse is a test stimulus, NOT a measured or rated MAUWBM peak.
power=[]
for idx,(v,r,capfactor,esr) in enumerate(itertools.product([3.2,3.3,3.4],[.05,.2,.5],[.8,1.2],[.05,.3])):
    lines=[f'Vs src 0 {v}',f'Rcable src lead {r}','Lcable lead uwb 1u',f'C3 uwb 0 {val("C3")}',f'Resr uwb bulk {esr}',f'C4 bulk 0 {val("C4")*capfactor}','Iload uwb 0 PULSE(0.034 0.150 1m 1u 1u 1m 4m)']
    d=sim('power_%02d'%idx,lines,'tran 1u 4m',['time','v(uwb)'])
    assert d['time'][-1]>=.004-1e-10
    lo,hi=min(d['v(uwb)']),max(d['v(uwb)'])
    power.append({'source_V':v,'wire_loop_R_ohm':r,'wire_L_uH':1,'C4_uF':val('C4')*capfactor*1e6,'C4_ESR_ohm':esr,'min_V':lo,'max_V':hi,'exceeds_manual_3p3V':hi>3.3+1e-6})
savecsv('Power_Sensitivity',power)
# Same interconnect and input; compare fitted C4 to absent C4, retaining C3.
fig,ax=plt.subplots(figsize=(8,4.5))
comparison=[]
for fitted in [False,True]:
    lines=['Vs src 0 3.3','Rcable src lead 0.2','Lcable lead uwb 1u',f'C3 uwb 0 {val("C3")}','Iload uwb 0 PULSE(0.034 0.150 1m 1u 1u 1m 4m)']
    if fitted:lines += ['Resr uwb bulk 0.1',f'C4 bulk 0 {val("C4")}']
    d=sim('cap_'+('fitted' if fitted else 'omitted'),lines,'tran 0.1u 3m',['time','v(uwb)'])
    assert d['time'][-1]>=.003-1e-10
    ax.plot([t*1e3 for t in d['time']],d['v(uwb)'],label='100 uF + 100 nF' if fitted else '100 nF only',lw=1)
    savecsv('Cap_'+('Fitted' if fitted else 'Omitted'),[{'time_s':t,'module_V':v} for t,v in zip(d['time'],d['v(uwb)'])])
    comparison.append({'C4_fitted':fitted,'min_V':min(d['v(uwb)']),'max_V':max(d['v(uwb)'])})
ax.axhline(3.3,color='#a33',ls='--',lw=1,label='Manual upper limit')
ax.set(xlabel='Time (ms)',ylabel='Carrier supply (V)',title='Assumed wiring/load pulse; ideal 3.3 V source\n0.2 ohm + 1 uH, 34 to 150 mA; not a converter/RF model')
ax.grid(alpha=.25);ax.legend(fontsize=8);fig.tight_layout();fig.savefig(O/'Carrier_Capacitor_Comparison.png',dpi=170);plt.close(fig)
# Reset pin internal pullup and Q1/Q2 on-resistance are unknown here: sensitivity only.
# A voltage controlled switch represents the intended open-drain path, not silicon.
reset=[]
for idx,(v,rp,ron) in enumerate(itertools.product([3.2,3.4],[1000,10000,100000],[.5,10])):
    lines=[f'Vs src 0 {v}',f'Rinternal src reset {rp}','Vctrl ctl 0 PWL(0 0 1m 0 1.001m 3.3 5m 3.3 5.001m 0 7m 0)',f'.model pull SW(Ron={ron} Roff=1e12 Vt=1.5 Vh=0.1)','Sdrain reset 0 ctl 0 pull','Cinput reset 0 50p']
    d=sim('reset_%02d'%idx,lines,'tran 10u 7m',['time','v(reset)'])
    low=[y for t,y in zip(d['time'],d['v(reset)']) if .002<t<.004]
    high=d['v(reset)'][-1]
    assert max(low)<.04 and abs(high-v)<1e-5 and d['time'][-1]>=.007-1e-10
    reset.append({'source_V':v,'assumed_module_pullup_ohm':rp,'assumed_NMOS_Ron_ohm':ron,'asserted_max_V':max(low),'released_V':high})
savecsv('Reset_Topology_Sensitivity',reset)
led=[]
# Constant forward-drop diode approximation; exact stock LED and RUN driver unqualified.
for idx,(v,vf,rf) in enumerate(itertools.product([3.2,3.4],[1.6,2.4],[.99,1.01])):
    r=val('R1')*rf
    d=sim('led_%02d'%idx,[f'Vs src 0 {v}',f'Rled src led {r}',f'Vforward led 0 {vf}'],'op',['i(vs)'])
    current=-d['i(vs)'][0];assert abs(current-(v-vf)/r)<1e-9
    led.append({'source_V':v,'assumed_forward_V':vf,'resistor_ohm':r,'branch_current_mA':current*1000})
savecsv('LED_Sensitivity',led)
report={'engine':'ngspice 46 bundled with KiCad 10.0.7','result':'All requested analyses reached endpoint; sensitivity results are not hardware qualification',
 'power_cases':len(power),'reset_cases':len(reset),'LED_cases':len(led),'capacitor_comparison':comparison,
 'LED_current_range_mA':[min(x['branch_current_mA'] for x in led),max(x['branch_current_mA'] for x in led)],
 'power_extrema_V':[min(x['min_V'] for x in power),max(x['max_V'] for x in power)],
 'assumptions':{'source':'Ideal DC 3.2/3.3/3.4 V, no DFR0570 feedback/startup model','load':'34-to-150 mA pulse, 1 us edges; 150 mA is an assumed stress stimulus','wire':'Total supply-and-return R=0.05/0.2/0.5 ohm; L=1 uH assumed','C4':'Native 100 uF; tolerance +/-20%, ESR 0.05/0.3 ohm assumed; actual capacitor unknown','reset':'Ideal controlled switch; internal pullup and input C assumed; no UWB firmware timing simulation','LED':'Forward drop 1.6/2.4 V assumed, native 2.2k resistor +/-1%'} ,
 'conclusions':['C4 affects load-edge ringing/droop in the assumed network; it is not an overvoltage clamp.','3.4 V source remains incompatible with the strict 3.3 V manual wording regardless of these capacitors.','Reset switch topology pulls down and releases under stated parameters; module 3-second behavior still requires real test.','Actual RUN pin current drive, LED brightness, UWB peak current and converter response remain unqualified.']}
(O/'Summary.json').write_text(json.dumps(report,indent=2));(O/'Ngspice_Log.txt').write_text('\n'.join(log))
print(json.dumps(report,indent=2))
