from pathlib import Path
import ctypes as c,os,json
R=Path(__file__).resolve().parents[2]/'Robot_V1/v0.4/review/preflight'
# Standalone compatibility probe; vendor model remains unchanged.
dll_dir=os.add_dll_directory('C:/Program Files/KiCad/10.0/bin');ng=c.CDLL('C:/Program Files/KiCad/10.0/bin/ngspice.dll');logs=[]
CB=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
@CB
def msg(s,i,p):logs.append(s.decode(errors='replace'));return 0
EX=c.CFUNCTYPE(c.c_int,c.c_int,c.c_bool,c.c_bool,c.c_int,c.c_void_p)
@EX
def ex(*a):return 0
ng.ngSpice_Init(msg,msg,ex,None,None,None,None)
os.chdir('C:/Program Files/KiCad/10.0/lib/ngspice')
for cm in Path('.').glob('*.cm'):
 ng.ngSpice_Command(('codemodel C:/PROGRA~1/KiCad/10.0/lib/ngspice/'+cm.name).encode())
ng.ngSpice_Command(b'set ngbehavior=ps')
lib=(R/'sources/DRV8874_TRANS.lib').as_posix()
deck=['DRV8874 vendor-model 100pct stall probe',f'.include "{lib}"','Vvm vm 0 6','Vref ref 0 3.3','Ven en 0 3.3','Vph ph 0 3.3','Vsleep sleep 0 PWL(0 0 1m 0 1.001m 3.3)','Rfault ref fault 10k','Rip ip 0 4.7k','Cfly cph cpl 22n','Ccp cp vm 100n','Cbulk vm 0 470u','Xdrv cph cpl en 0 0 ip fault sleep o1 o2 0 0 ph 0 cp vm ref DRV8874_TRANS','Rm o1 ml 2.142857','Lm ml o2 500u','.options method=gear reltol=0.003','.end']
(R/'vendor_stall.cir').write_text('\n'.join(deck)+'\n')
a=(c.c_char_p*(len(deck)+1))(*[s.encode() for s in deck],None);ret=ng.ngSpice_Circ(a)
(R/'Vendor_Model_Log.txt').write_text('\n'.join(logs))
if ret:raise SystemExit('Vendor parse failed '+str(ret))
ret=ng.ngSpice_Command(b'tran .5u 8m 0 .5u');(R/'Vendor_Model_Log.txt').write_text('\n'.join(logs));print('Return',ret,'\n'.join(logs[-15:]))
class Vec(c.Structure):_fields_=[('name',c.c_char_p),('type',c.c_int),('flags',c.c_short),('real',c.POINTER(c.c_double)),('comp',c.c_void_p),('length',c.c_int)]
ng.ngGet_Vec_Info.restype=c.POINTER(Vec)
import csv
vecs=[]
for n in ['time','i(lm)','v(ip)','v(fault)']:
 p=ng.ngGet_Vec_Info(n.encode());assert p,n;vecs.append(list(p.contents.real[:p.contents.length]))
assert vecs[0][-1]>=.008-1e-8, 'Vendor transient incomplete: inspect log; do not interpret as PASS'
with (R/'Vendor_Stall.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['time_s','motor_current_A','IPROPI_V','nFAULT_V']);w.writerows(zip(*vecs))
print('Peak current',max(vecs[1]),'final',vecs[1][-1])
