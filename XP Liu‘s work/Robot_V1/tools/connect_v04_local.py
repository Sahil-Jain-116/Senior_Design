"""Complete local bypass loops and bridge isolated power-plane regions."""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

from pathlib import Path
import pcbnew as k, json
from v04_geometry import Geometry,add_path,v,mm
R=Path(__file__).resolve().parents[1]/'v0.4';b=k.LoadBoard(str(R.parents[1]/'tmp/v04-research/power-plane.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()}
def pad(r,n):return next(p for p in fps[r].Pads() if p.GetNumber()==n)
def via(net,pos):
    t=k.PCB_VIA(b);t.SetPosition(pos);t.SetWidth(mm(.7));t.SetDrill(mm(.3));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet(net));b.Add(t)
def escape(p):
    if p.GetAttribute()==k.PAD_ATTRIB_PTH:return p.GetPosition()
    g=Geometry(b,p.GetNetname(),width=.25);pts=g.search(p.GetPosition(),radius=10);add_path(b,p.GetNetname(),pts);via(p.GetNetname(),pts[-1]);return pts[-1]
def connect(net,a,c,width=.25,layer=k.F_Cu,radius=20):
    g=Geometry(b,net,layer,width);pts=g.search(a,c,radius=radius);add_path(b,net,pts,width,layer)
    print('Connected',net,'length',sum(((c-a).EuclideanNorm()/1e6) for a,c in zip(pts,pts[1:])),flush=True)
# Use two parallel 0.3 mm drills on each VM entry. Staggering the original
# large via blocked the VCP pin; these fit the 0.65 mm lead spacing.
tracks=list(b.GetTracks())
for t in tracks:
    if t.GetNetname()=='CAM_A_3V3_RETURN':b.Remove(t)
    if t.GetNetname()=='+3V3':
        p=t.GetPosition()
        if mm(165.5)<p.x<mm(167.2) and mm(120)<p.y<mm(120.5):b.Remove(t)
add_path(b,'+3V3',[v(167.1,120.325),v(165.9,120.325)],.25)
t=k.PCB_VIA(b);t.SetPosition(v(165.9,120.325));t.SetWidth(mm(.6));t.SetDrill(mm(.3));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet('+3V3'));b.Add(t)
for cx in [70,170]:
    old=v(cx+4.7,120.3);new=v(cx+4,120.975)
    for t in tracks:
        if t.GetNetname()!='VMOTOR_6V':continue
        if isinstance(t,k.PCB_VIA) and (t.GetPosition()-old).EuclideanNorm()<mm(.01):b.Remove(t)
        elif not isinstance(t,k.PCB_VIA):
            if t.GetLayer()==k.F_Cu and min(t.GetStart().x,t.GetEnd().x)>=mm(cx+2.8) and max(t.GetStart().x,t.GetEnd().x)<=mm(cx+4.8) and min(t.GetStart().y,t.GetEnd().y)>mm(120):b.Remove(t)
            else:
                if (t.GetStart()-old).EuclideanNorm()<mm(.01):t.SetStart(new)
                if (t.GetEnd()-old).EuclideanNorm()<mm(.01):t.SetEnd(new)
    add_path(b,'VMOTOR_6V',[v(cx+2.9,120.975),v(cx+4.8,120.975)],.3)
    add_path(b,'VMOTOR_6V',[new,v(cx+4.8,120.975)],.7,k.B_Cu)
    for x in [cx+4,cx+4.8]:
        t=k.PCB_VIA(b);t.SetPosition(v(x,120.975));t.SetWidth(mm(.6));t.SetDrill(mm(.3));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet('VMOTOR_6V'));b.Add(t)
k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
local_vm=[t for t in b.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetNetname()=='VMOTOR_6V' and t.GetLayer()==k.In2_Cu and min(t.GetStart().x,t.GetEnd().x)>mm(173) and max(t.GetStart().y,t.GetEnd().y)<mm(125)]
for t in local_vm:b.Remove(t)
connect('VMOTOR_6V',v(174,120.975),pad('C13','1').GetPosition(),1.5,k.B_Cu,25)
connect('VMOTOR_6V',v(178.8411,119.0385),pad('C13','1').GetPosition(),.7,k.B_Cu,25)
for u,c in [('U2','C6'),('U3','C11')]:
    a=pad(u,'12');d=pad(c,'1')
    try:connect(a.GetNetname(),a.GetPosition(),d.GetPosition(),radius=16)
    except RuntimeError:
        s=escape(a);t=escape(d);connect(a.GetNetname(),s,t,layer=k.B_Cu,radius=22)
    k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
for a,d in [(pad('U15','2'),pad('JP3','1')),(pad('U3','4'),pad('R8','2')),(pad('U9','25'),pad('R8','2'))]:
    print('Connecting',a.GetParentFootprint().GetReference(),a.GetNumber(),flush=True)
    try:
        if a.GetNetname()!='FAULT_R_N':raise RuntimeError()
        connect(a.GetNetname(),a.GetPosition(),d.GetPosition(),radius=120)
    except RuntimeError:
        s=escape(a);t=escape(d);connect(a.GetNetname(),s,t,layer=k.B_Cu,radius=120)
    k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
for a in [pad('U15','1'),pad('U15','4'),pad('U15','14'),pad('C36','1')]:
    s=escape(a);connect(a.GetNetname(),s,pad('J22','5').GetPosition(),layer=k.B_Cu,radius=25)
esc={r:v(x,y) for r,p,x,y in json.loads((R/'review/Power_Plane_Escapes.json').read_text())}
for a,c in [(esc['C35'],pad('R30','1').GetPosition()),(esc['U5'],esc['C16']),(esc['R1'],esc['C21']),(pad('J17','2').GetPosition(),pad('PS1','3').GetPosition())]:
    connect('+3V3',a,c,.7,k.B_Cu,100);k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
pad('J15','1').SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
