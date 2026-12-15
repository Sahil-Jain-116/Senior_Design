"""Reinforce battery trunks and provide copper spreading for the paid diode."""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

from pathlib import Path
import pcbnew as k,json
from v04_geometry import Geometry,v,mm
R=Path(__file__).resolve().parents[1]/'v0.4';b=k.LoadBoard(str(R.parents[1]/'tmp/v04-research/clean-routed.kicad_pcb'))
tracks=list(b.GetTracks());pads=[p for f in b.GetFootprints() for p in f.Pads()];changes=[]
for t in tracks:
    if isinstance(t,k.PCB_VIA) or t.GetNetname() not in ['BAT_FUSED','BAT_PROTECTED','BAT_SW']:continue
    # The long branch to R22 only carries battery-divider microamps.
    if t.GetNetname()=='BAT_SW' and min(t.GetStart().y,t.GetEnd().y)<mm(135.2):
        if min(t.GetStart().x,t.GetEnd().x)<mm(112.3):t.SetWidth(mm(.25));continue
    for width in [3.0,2.5,2.0,1.5]:
        sh=k.SHAPE_SEGMENT(t.GetStart(),t.GetEnd(),mm(width));ok=True
        for o in tracks+pads:
            if o.GetNetname()==t.GetNetname() or not o.IsOnLayer(t.GetLayer()):continue
            if o.GetEffectiveShape(t.GetLayer()).Collide(sh,mm(.205)):ok=False;break
        if ok:t.SetWidth(mm(width));changes.append((t.GetNetname(),width));break
# Non-overlapping copper envelopes, spread onto the bottom with thermal vias.
for net,y1,y2 in [('BAT_FUSED',137,147.3),('BAT_PROTECTED',149,156)]:
    for layer in [k.F_Cu,k.B_Cu]:
        z=k.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet(net));z.SetAssignedPriority(5);z.SetLocalClearance(mm(.25));z.SetMinThickness(mm(.2));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
        po=z.Outline();po.NewOutline()
        for x,y in [(60,y1),(79,y1),(79,y2),(60,y2)]:po.Append(mm(x),mm(y))
        b.Add(z)
    geom=Geometry(b,net);count=0
    for x in [68,69,70,71,75,76,77,78]:
        for y in [y1+1,y2-1]:
            if not geom.via_ok(x,y):continue
            t=k.PCB_VIA(b);t.SetPosition(v(x,y));t.SetWidth(mm(.7));t.SetDrill(mm(.3));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet(net));t.SetIsFree(True);b.Add(t);count+=1
    print(net,'thermal vias',count)
for f in b.GetFootprints():
    if f.GetReference()=='D1':
        for p in f.Pads():p.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
(R/'review/Battery_Copper.json').write_text(json.dumps(changes,indent=2))
print('Battery copper reinforced')
