"""Connect the last power island, stitch ground and place legible references."""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

from pathlib import Path
import pcbnew as k, math, json,sys
from v04_geometry import Geometry,add_path,v,mm
R=Path(__file__).resolve().parents[1]/'v0.4';b=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'))
fps=list(b.GetFootprints());tracks=list(b.GetTracks());zones=list(b.Zones());draws=list(b.GetDrawings())
if '--silk-only' not in sys.argv:
    end=next(p.GetPosition() for f in fps if f.GetReference()=='J14' for p in f.Pads() if p.GetNumber()=='1')
    g=Geometry(b,'+3V3',k.B_Cu,.7);pts=g.search(v(128.05,59),end,radius=30);add_path(b,'+3V3',pts,.7,k.B_Cu)
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
    # Via annuli must fit both outer ground pours; avoid all pad openings.
    ground=[z for z in zones if z.GetNetname()=='GND' and not z.GetIsRuleArea()]
    pads=[p for f in fps for p in f.Pads()];count=0
    for x in range(54,188,8):
        for y in range(54,168,8):
            ring=[v(x+.6*math.cos(a*math.pi/4),y+.6*math.sin(a*math.pi/4)) for a in range(8)]
            if any(p.GetEffectiveShape(k.F_Cu).Collide(k.SHAPE_CIRCLE(v(x,y),mm(.5)),mm(.2)) for p in pads):continue
            if any(isinstance(t,k.PCB_VIA) and (t.GetPosition()-v(x,y)).EuclideanNorm()<mm(1) for t in tracks):continue
            if not all(any(z.GetLayer()==layer and all(z.GetFilledPolysList(layer).Contains(p) for p in ring) for z in ground) for layer in [k.F_Cu,k.B_Cu]):continue
            t=k.PCB_VIA(b);t.SetPosition(v(x,y));t.SetWidth(mm(.7));t.SetDrill(mm(.3));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet('GND'));b.Add(t);count+=1
    print('Added ground stitching',count)
def box(o,pad=0):
    a=o.GetBoundingBox();return [k.ToMM(a.GetLeft())-pad,k.ToMM(a.GetTop())-pad,k.ToMM(a.GetRight())+pad,k.ToMM(a.GetBottom())+pad]
def overlap(a,c):return a[0]<c[2] and a[2]>c[0] and a[1]<c[3] and a[3]>c[1]
obs=[]
for f in fps:
    if f.GetReference() in ['PS1','PS2']:
        c=f.GetPosition()
        for gg in f.GraphicalItems():
            if gg.GetLayer()==k.F_SilkS:
                gg.SetStart(v(k.ToMM(c.x)-10,k.ToMM(c.y)-12));gg.SetEnd(v(k.ToMM(c.x)+10,k.ToMM(c.y)+12))
        ff=k.FOOTPRINT(f);ff.SetPosition(v(0,0));ff.SetOrientationDegrees(0)
        k.PCB_IO_MGR.FindPlugin(k.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(R/'Robot_V1.pretty'),ff)
    cy=[box(g,.12) for g in f.GraphicalItems() if g.GetLayer()==k.F_CrtYd]
    if f.GetReference()=='U9':obs.extend([[72.1,50.1,91.9,70.6],[57.8,29.1,106.2,50.4]])
    elif cy:obs.append([min(a[0] for a in cy),min(a[1] for a in cy),max(a[2] for a in cy),max(a[3] for a in cy)])
    for g in f.GraphicalItems():
        if g.GetLayer()==k.F_SilkS:obs.append(box(g,.15))
    obs.extend(box(p,.22) for p in f.Pads())
def place(t,cx,cy,rad):
    opts=[(i*.5,j*.5) for i in range(-rad,rad+1) for j in range(-rad,rad+1)];opts.sort(key=lambda a:a[0]**2+a[1]**2+.2*abs(a[0]))
    for dx,dy in opts:
        t.SetPosition(v(cx+dx,cy+dy));bb=box(t,.13)
        if bb[0]<50.7 or bb[1]<50.7 or bb[2]>189.3 or bb[3]>169.3:continue
        if not any(overlap(bb,o) for o in obs):obs.append(bb);return
    raise RuntimeError('No silk space: '+t.GetText())
for d in draws:
    if d.GetLayer()!=k.F_SilkS:continue
    if isinstance(d,k.PCB_TEXT):
        if 'MODULE' in d.GetText() or 'CRADLE' in d.GetText():
            # Printed inside the insulating module envelope by intention.
            if 'MODULE' in d.GetText():d.SetPosition(v(129 if '3V3' in d.GetText() else 165.5,149 if '3V3' in d.GetText() else 151))
            else:d.SetLayer(k.F_Fab)
            continue
        p=d.GetPosition();place(d,k.ToMM(p.x),k.ToMM(p.y),30)
for f in sorted(fps,key=lambda f:(not f.GetReference().startswith(('U','J')),f.GetReference())):
    t=f.Reference()
    if not t.IsVisible():continue
    t.SetTextSize(v(.85,.85));t.SetTextThickness(mm(.13));t.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T))
    p=f.GetPosition();place(t,k.ToMM(p.x),k.ToMM(p.y),35)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
print('Power, ground and references complete')
