"""Add assembly values without changing electrical Value/Reference fields.

Targeted presentation edit for the current native v0.4. Back up before use.
Existing labels created by this script are detected by their text content.
"""
from pathlib import Path
import json,re,math
import pcbnew as k
from v04_geometry import v,mm
R=Path(__file__).resolve().parents[1]/'v0.4';b=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'))
fps=list(b.GetFootprints());draws=list(b.GetDrawings());tracks=list(b.GetTracks());zones=list(b.Zones())
def box(o,pad=0):
    a=o.GetBoundingBox();return [k.ToMM(a.GetLeft())-pad,k.ToMM(a.GetTop())-pad,k.ToMM(a.GetRight())+pad,k.ToMM(a.GetBottom())+pad]
def overlap(a,c):return a[0]<c[2] and a[2]>c[0] and a[1]<c[3] and a[3]>c[1]
obs=[];generated=[]
for f in fps:
    for g in list(f.GraphicalItems()):
        if isinstance(g,k.PCB_TEXT) and g.GetText().startswith('${REFERENCE}'):
            f.Remove(g);g.thisown=True;generated.append(g)
    cy=[box(g,.12) for g in f.GraphicalItems() if g.GetLayer()==k.F_CrtYd]
    if f.GetReference()=='U9':obs.extend([[72.1,50.1,91.9,70.6],[57.8,29.1,106.2,50.4]])
    elif cy:obs.append([min(a[0] for a in cy),min(a[1] for a in cy),max(a[2] for a in cy),max(a[3] for a in cy)])
    for g in f.GraphicalItems():
        if g.GetLayer()==k.F_SilkS:obs.append(box(g,.17))
    obs.extend(box(p,.24) for p in f.Pads())

def place(t,cx,cy,rad=28,formats=None):
    opts=[(i*.5,j*.5) for i in range(-rad,rad+1) for j in range(-rad,rad+1)]
    opts.sort(key=lambda a:a[0]**2+a[1]**2+.1*abs(a[0]))
    for dx,dy in opts:
      for text in (formats or [t.GetText()]):
        t.SetText(text);t.SetPosition(v(cx+dx,cy+dy));bb=box(t,.15)
        if bb[0]<50.7 or bb[1]<50.7 or bb[2]>189.3 or bb[3]>169.3:continue
        if not any(overlap(bb,o) for o in obs):obs.append(bb);return
    raise RuntimeError('No silk space: '+t.GetText())

# Keep the electrical interface labels at their prior approved positions.
for d in draws:
    if d.GetLayer()!=k.F_SilkS or not isinstance(d,k.PCB_TEXT):continue
    if d.GetText()=='RESET':d.SetPosition(v(100.6,74.7))
    obs.append(box(d,.17))

models={'U9':'ESP32-S3 N16','U12':'TLV803EA30','U13':'TPD2E2U06','U18':'74LVC1G08','U5':'74LVC125A',
        'U2':'DRV8874','U3':'DRV8874','U14':'TMUX1511','U15':'TMUX1511','U16':'TMUX1511','D1':'SBM1040'}
def label(f):
    ref=f.GetReference();val=f.GetValue()
    if ref in models:return models[ref]
    if ref.startswith('Q'):return '2N7002'
    if ref.startswith('R'):return val.split()[0]
    if ref.startswith('C'):
        cap=val.split()[0];return cap+'F'
    return None

result=[];labels=[]
# Crowded controller/USB labels first. Their positions remain local to the part.
ordered=sorted(fps,key=lambda f:(k.ToMM(f.GetPosition().y)>=95,not f.GetReference().startswith('U'),k.ToMM(f.GetPosition().y),k.ToMM(f.GetPosition().x)))
for f in ordered:
    ref=f.GetReference();val=label(f);p=f.GetPosition();cx,cy=k.ToMM(p.x),k.ToMM(p.y)
    if val is None:
        t=f.Reference()
        if not t.IsVisible():continue
        t.SetTextSize(v(.9,.9));t.SetTextThickness(mm(.15));t.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T))
        place(t,cx,cy);continue
    f.Reference().SetVisible(False)
    sep='\n' if ref.startswith(('U','D')) else ' '
    t=k.PCB_TEXT(f);t.SetText('${REFERENCE}'+sep+val+('\nDNP' if f.IsDNP() else ''));t.SetLayer(k.F_SilkS)
    t.SetTextSize(v(.9,.9));t.SetTextThickness(mm(.15));t.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T));t.SetKeepUpright(True)
    f.Add(t);labels.append(t)
    # Axial footprint origins are at pad 1, not the resistor body center.
    pads=list(f.Pads())
    if ref.startswith('R') and len(pads)==2:
        cx=sum(k.ToMM(p.GetPosition().x) for p in pads)/2;cy=sum(k.ToMM(p.GetPosition().y) for p in pads)/2
    if ref=='U9':cx,cy=82,73
    formats=None
    if not ref.startswith(('U','D')):
        formats=['${REFERENCE}\n'+val+('\nDNP' if f.IsDNP() else ''),'${REFERENCE} '+val+('\nDNP' if f.IsDNP() else '')]
    place(t,cx,cy,formats=formats)
    result.append({'reference':ref,'silk':t.GetShownText(False),'position_mm':[k.ToMM(t.GetPosition().x),k.ToMM(t.GetPosition().y)],'offset_from_body_center_mm':round(math.hypot(k.ToMM(t.GetPosition().x)-cx,k.ToMM(t.GetPosition().y)-cy),2)})
k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
(R/'review/Silkscreen_Labels.json').write_text(json.dumps(result,indent=2)+'\n')
print('Added',len(result),'value/model labels; electrical fields unchanged; maximum placement offset',max(x['offset_from_body_center_mm'] for x in result))
