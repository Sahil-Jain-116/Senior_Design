"""Refine a routed draft: ground stitching, courtyard spacing and legible silk."""
from pathlib import Path
import json, math, sys
import pcbnew as k
src=Path(sys.argv[1]);dst=Path(sys.argv[2]);b=k.LoadBoard(str(src))
tracks=list(b.GetTracks());fps=list(b.GetFootprints());draws=list(b.GetDrawings());zones=list(b.Zones())
mm=k.FromMM
def pt(x,y):return k.VECTOR2I(mm(x),mm(y))
def box(o,pad=0):
    r=o.GetBoundingBox();return [k.ToMM(r.GetLeft())-pad,k.ToMM(r.GetTop())-pad,k.ToMM(r.GetRight())+pad,k.ToMM(r.GetBottom())+pad]
def overlap(a,c):return a[0]<c[2] and a[2]>c[0] and a[1]<c[3] and a[3]>c[1]
for t in tracks:
    if not isinstance(t,k.PCB_VIA) and t.GetWidth()<mm(.16):t.SetWidth(mm(.16))
    if str(t.m_Uuid.AsString())=='2f2593cb-1b43-422a-8308-ae8b8ea22dde':b.Remove(t)
for f in fps:
    if f.GetReference().startswith('TP'):f.SetAttributes(f.GetAttributes() & ~k.FP_EXCLUDE_FROM_BOM)
    if f.GetReference()=='C15' and '--keep-placement' not in sys.argv:f.SetPosition(pt(106,98.65))
    if f.GetReference() in ['U18','J18']:
        for p in f.Pads():
            if p.GetNumber()=='3':p.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
# Stitch only where a complete annulus fits existing copper on both layers,
# with extra allowance for clearances; keep all drilled vias outside solder pads.
ground=[z for z in zones if not z.GetIsRuleArea() and z.GetNetname()=='GND']
padboxes=[box(p,.5) for f in fps for p in f.Pads()]
placed=[]
for x in range(53,148,5):
    for y in range(53,148,5):
        if any(a[0]<x<a[2] and a[1]<y<a[3] for a in padboxes):continue
        if any(isinstance(t,k.PCB_VIA) and math.hypot(k.ToMM(t.GetPosition().x)-x,k.ToMM(t.GetPosition().y)-y)<.8 for t in tracks):continue
        ring=[pt(x+.52*math.cos(a*math.pi/4),y+.52*math.sin(a*math.pi/4)) for a in range(8)]
        if not all(any(z.GetLayer()==layer and all(z.GetFilledPolysList(layer).Contains(p) for p in ring) for z in ground) for layer in [k.F_Cu,k.B_Cu]):continue
        v=k.PCB_VIA(b);v.SetNet(b.FindNet('GND'));v.SetPosition(pt(x,y));v.SetWidth(mm(.65));v.SetDrill(mm(.3));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);b.Add(v);placed.append([x,y])
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
# Find space for references outside component courtyards and mask openings.
if '--keep-silk' in sys.argv:
    k.SaveBoard(str(dst),b)
    print(json.dumps({'ground_stitch_vias':len(placed),'silk':'preserved','output':str(dst)}))
    sys.exit(0)
obstacles=[]
for f in fps:
    cy=[box(g,.15) for g in f.GraphicalItems() if g.GetLayer()==k.F_CrtYd]
    if f.GetReference()=='U9':obstacles.extend([[72.1,50.1,91.9,70.6],[57.8,29.1,106.2,50.4]])
    elif cy:obstacles.append([min(a[0] for a in cy),min(a[1] for a in cy),max(a[2] for a in cy),max(a[3] for a in cy)])
    for g in f.GraphicalItems():
        if g.GetLayer() in [k.F_CrtYd,k.F_SilkS]:obstacles.append(box(g,.16))
    obstacles.extend(box(p,.22) for p in f.Pads())
for d in draws:
    if d.GetLayer()!=k.F_SilkS:continue
    if isinstance(d,k.PCB_TEXT):
        if min(d.GetTextSize().x,d.GetTextSize().y)<mm(.8):d.SetTextSize(pt(.8,.8))
        c=d.GetPosition();cx=k.ToMM(c.x);cy=k.ToMM(c.y)
        offsets=[(i*.5,j*.5) for i in range(-24,25) for j in range(-24,25)]
        offsets.sort(key=lambda a:a[0]**2+a[1]**2)
        for dx,dy in offsets:
            d.SetPosition(pt(cx+dx,cy+dy));bb=box(d,.16)
            if bb[0]<50.6 or bb[1]<50.6 or bb[2]>149.4 or bb[3]>149.4:continue
            if not any(overlap(bb,o) for o in obstacles):break
        else:raise RuntimeError('No caption space: '+d.GetText())
    obstacles.append(box(d,.16))
unplaced=[]
for f in sorted(fps,key=lambda f:(not f.GetReference().startswith(('U','J')),f.GetReference())):
    r=f.Reference()
    if not r.IsVisible():continue
    r.SetTextSize(pt(.8,.8));r.SetTextThickness(mm(.12));r.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T))
    c=f.GetPosition();cx=k.ToMM(c.x);cy=k.ToMM(c.y)
    offsets=[(i*.5,j*.5) for i in range(-27,28) for j in range(-27,28)]
    offsets.sort(key=lambda a:a[0]**2+a[1]**2+.2*abs(a[0]))
    for dx,dy in offsets:
        r.SetPosition(pt(cx+dx,cy+dy));bb=box(r,.12)
        if bb[0]<50.6 or bb[1]<50.6 or bb[2]>149.4 or bb[3]>149.4:continue
        if not any(overlap(bb,o) for o in obstacles):obstacles.append(bb);break
    else:unplaced.append(f.GetReference())
k.SaveBoard(str(dst),b)
print(json.dumps({'ground_stitch_vias':len(placed),'unplaced_refs':unplaced,'output':str(dst)}))
