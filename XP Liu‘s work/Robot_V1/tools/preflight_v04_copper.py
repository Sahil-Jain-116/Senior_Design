"""Extract route-only resistance estimates from current native PCB; not ampacity."""
from pathlib import Path
import pcbnew as k,json,math,heapq,collections
r=Path(__file__).resolve().parents[1]/'v0.4';b=k.LoadBoard(str(r/'Robot_V1.kicad_pcb'));g=collections.defaultdict(list);coords={};rho=1.724e-8
node=lambda p,layer,net:(net,p.x,p.y,layer)
def edge(a,c,res):g[a].append((c,res));g[c].append((a,res))
seg=[]
for t in b.GetTracks():
 if isinstance(t,k.PCB_VIA):
  a=node(t.GetPosition(),k.F_Cu,t.GetNetCode());c=node(t.GetPosition(),k.B_Cu,t.GetNetCode());d=k.ToMM(t.GetDrillValue())/1000;pl=20e-6;res=rho*.0016/(math.pi*(d*pl+pl*pl));edge(a,c,res);continue
 a=node(t.GetStart(),t.GetLayer(),t.GetNetCode());c=node(t.GetEnd(),t.GetLayer(),t.GetNetCode());l=k.ToMM(t.GetLength())/1000;w=k.ToMM(t.GetWidth())/1000;res=rho*l/(w*35e-6);edge(a,c,res)
 if t.GetNetname() in ['BAT_FUSED','BAT_PROTECTED','BAT_SW','VMOTOR_6V','+3V3','+5V_SYS']:
  seg.append(dict(net=t.GetNetname(),layer=b.GetLayerName(t.GetLayer()),width_mm=w*1000,length_mm=l*1000,resistance_20C_mohm=res*1000))
fps={f.GetReference():f for f in b.GetFootprints()};nodes=list(g)
for ref,f in fps.items():
 for p in f.Pads():
  pn=(ref,p.GetNumber());net=p.GetNetname()
  # Coincident geometry alone cannot cross nets; every node is checked against tracks below.
  for n in nodes:
   if p.GetNetCode()==n[0] and p.IsOnLayer(n[3]) and p.HitTest(k.VECTOR2I(n[1],n[2])):edge(pn,n,0)
def path(a,z):
 q=[(0,str(a),a)];dist={a:0}
 while q:
  d,_,u=heapq.heappop(q)
  if u==z:return d
  if d>dist[u]:continue
  for v,w in g[u]:
   nd=d+w
   if nd<dist.get(v,1e9):dist[v]=nd;heapq.heappush(q,(nd,str(v),v))
 return None
checks=[]
for a,z,amps in [(('J1','1'),('D1','1'),5.31),(('D1','3'),('J2','1'),5.31),(('J2','2'),('J3','1'),4),(('J2','2'),('PS1','1'),1),(('J3','3'),('U2','11'),1.727),(('J3','3'),('U3','11'),1.727)]:
 # Verify endpoints share the same electrical net before any geometric query.
 pa=next(p for p in fps[a[0]].Pads() if p.GetNumber()==a[1]);pz=next(p for p in fps[z[0]].Pads() if p.GetNumber()==z[1]);assert pa.GetNetname()==pz.GetNetname(),(a,z)
 ohm=path(a,z);checks.append(dict(start=a,end=z,net=pa.GetNetname(),test_current_A=amps,R20_mohm=None if ohm is None else ohm*1000,drop80_mV=None if ohm is None else amps*ohm*(1+.00393*60)*1000,scope='Single minimum-resistance routed path, zones/pad spreading/contact losses excluded; missing path may be connected through zones'))
out={'assumptions':'1oz=35um trace copper; 20um via wall assumed, 1.6mm via length. Single-route estimates, not solved copper-plane resistance or thermal certification.','routes':checks,'segments':seg}
(r/'review/preflight/Copper_Path_Estimates.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(checks,indent=2))
