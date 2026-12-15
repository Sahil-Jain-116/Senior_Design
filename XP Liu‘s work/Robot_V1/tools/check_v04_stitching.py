"""Replace tentative stitching with clearance checks on every copper layer."""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

from pathlib import Path
import pcbnew as k,math,json
from v04_geometry import Geometry,v,mm
R=Path(__file__).resolve().parents[1]/'v0.4';b=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'))
old=k.LoadBoard(str(R.parents[1]/'tmp/v04-research/before-polish.kicad_pcb'))
oldids={t.m_Uuid.AsString() for t in old.GetTracks()};tracks=list(b.GetTracks())
for t in tracks:
    if isinstance(t,k.PCB_VIA) and t.m_Uuid.AsString() not in oldids:b.Remove(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
ground=[z for z in b.Zones() if z.GetNetname()=='GND' and not z.GetIsRuleArea()]
geom=Geometry(b,'GND');added=[]
for x in range(54,188,8):
    for y in range(54,168,8):
        if not geom.via_ok(x,y):continue
        ring=[v(x+.6*math.cos(a*math.pi/4),y+.6*math.sin(a*math.pi/4)) for a in range(8)]
        if not all(any(z.GetLayer()==layer and all(z.GetFilledPolysList(layer).Contains(p) for p in ring) for z in ground) for layer in [k.F_Cu,k.B_Cu]):continue
        if any(isinstance(t,k.PCB_VIA) and t.m_Uuid.AsString() in oldids and (t.GetPosition()-v(x,y)).EuclideanNorm()<mm(1) for t in tracks):continue
        t=k.PCB_VIA(b);t.SetPosition(v(x,y));t.SetWidth(mm(.7));t.SetDrill(mm(.3));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet('GND'));b.Add(t);added.append(t.m_Uuid.AsString())
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
(R/'review/Ground_Stitching.json').write_text(json.dumps({'added':len(added),'uuids':added,'clearance_check':'all copper layers plus outer ground polygons'},indent=2))
print('Checked ground stitching:',len(added))
