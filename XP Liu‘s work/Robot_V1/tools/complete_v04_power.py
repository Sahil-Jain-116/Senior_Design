"""Complete the 3.3 V distribution plane with clearance-checked pad escapes."""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

from pathlib import Path
import math, json
import pcbnew as k
from v04_geometry import Geometry,add_path
R=Path(__file__).resolve().parents[1]/'v0.4';TMP=R.parents[1]/'tmp/v04-research'
b=k.LoadBoard(str(TMP/'pass2.kicad_pcb'));mm=k.FromMM
def v(x,y):return k.VECTOR2I(mm(x),mm(y))
tracks=list(b.GetTracks());zones=list(b.Zones());fps=list(b.GetFootprints());pads=[p for f in fps for p in f.Pads()]
removed_nets={'+3V3','FAULT_R_N'}
for t in tracks:
    if t.GetNetname() in removed_nets:b.Remove(t)
for z in zones:
    if not z.GetIsRuleArea():b.Remove(z)
active=[t for t in tracks if t.GetNetname() not in removed_nets]
def layer_has(o,layer):return o.IsOnLayer(layer)
def clear(shape,net,layer=None,ownpads=False):
    for o in pads+active:
        if o.GetNetname()==net and not ownpads:continue
        if layer is not None and not o.IsOnLayer(layer):continue
        if layer is None:
            if isinstance(o,k.PCB_TRACK) and not isinstance(o,k.PCB_VIA):
                sh=o.GetEffectiveShape(o.GetLayer())
            else:sh=o.GetEffectiveShape(k.F_Cu)
        else:sh=o.GetEffectiveShape(layer)
        if sh.Collide(shape,mm(.21)):return False
    return True
def addvia(net,x,y):
    t=k.PCB_VIA(b);t.SetPosition(v(x,y));t.SetWidth(mm(.7));t.SetDrill(mm(.3));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet(net));b.Add(t);active.append(t)
def addtrack(net,a,c,w=.3,layer=k.F_Cu):
    t=k.PCB_TRACK(b);t.SetStart(a);t.SetEnd(c);t.SetWidth(mm(w));t.SetLayer(layer);t.SetNet(b.FindNet(net));b.Add(t);active.append(t)
placed=[]
for p in pads:
    if p.GetNetname()!='+3V3' or p.GetAttribute()!=k.PAD_ATTRIB_SMD:continue
    a=p.GetPosition();x=k.ToMM(a.x);y=k.ToMM(a.y);found=False
    for r in [i*.2 for i in range(5,26)]:
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
            nx=x+dx*r;ny=y+dy*r;c=v(nx,ny)
            if not (51<nx<189 and 51<ny<169):continue
            if not clear(k.SHAPE_CIRCLE(c,mm(.35)),'+3V3'):continue
            if any(o.GetEffectiveShape(k.F_Cu).Collide(k.SHAPE_CIRCLE(c,mm(.15)),mm(.2)) for o in pads):continue
            w=.3 if p.GetParentFootprint().GetReference().startswith('U') else .5
            if not clear(k.SHAPE_SEGMENT(a,c,mm(w)),'+3V3',k.F_Cu):continue
            addtrack('+3V3',a,c,w);addvia('+3V3',nx,ny)
            placed.append([p.GetParentFootprint().GetReference(),p.GetNumber(),nx,ny]);found=True;break
        if found:break
    if not found:
        w=.25
        print('Local escape',p.GetParentFootprint().GetReference(),p.GetNumber(),flush=True)
        geom=Geometry(b,'+3V3',width=w)
        pts=geom.search(a,radius=8)
        add_path(b,'+3V3',pts,w);nx=k.ToMM(pts[-1].x);ny=k.ToMM(pts[-1].y);addvia('+3V3',nx,ny)
        placed.append([p.GetParentFootprint().GetReference(),p.GetNumber(),nx,ny])
for layer in [k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu]:
    z=k.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet('+3V3' if layer==k.In2_Cu else 'GND'));z.SetLocalClearance(mm(.2))
    z.SetThermalReliefGap(mm(.25));z.SetThermalReliefSpokeWidth(mm(.4));z.SetMinThickness(mm(.2));z.SetPadConnection(k.ZONE_CONNECTION_THERMAL)
    po=z.Outline();po.NewOutline()
    for x,y in [(50.5,50.5),(189.5,50.5),(189.5,169.5),(50.5,169.5)]:po.Append(mm(x),mm(y))
    b.Add(z)
for f in fps:
    for p in f.Pads():
        if f.GetReference() in ['U2','U3','U9','J21'] and p.GetNetname()=='GND':p.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
(R/'review/Power_Plane_Escapes.json').write_text(json.dumps(placed,indent=2))
print('Added',len(placed),'short 3.3 V pad escapes and In2 distribution plane')
