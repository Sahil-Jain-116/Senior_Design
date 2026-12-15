"""Record native PCB geometry and electrical layout metrics; no hardware claims."""
from pathlib import Path
import json, math, collections, sys
import pcbnew as k
ROOT=Path(__file__).resolve().parents[1]/'v0.3'
b=k.LoadBoard(str(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'Robot_V1.kicad_pcb'))
tracks=list(b.GetTracks());fps=list(b.GetFootprints());pads=[p for f in fps for p in f.Pads()]; padrefs={p.m_Uuid.AsString():f.GetReference() for f in fps for p in f.Pads()}
def xy(p):return [round(k.ToMM(p.x),5),round(k.ToMM(p.y),5)]
metrics={};viapad=[]
for t in tracks:
    n=t.GetNetname();d=metrics.setdefault(n,{'length_mm':0,'vias':0,'min_width_mm':None,'layers':set(),'length_by_width_mm':{}})
    if isinstance(t,k.PCB_VIA):
        d['vias']+=1
        for p in pads:
            if p.GetAttribute()!=k.PAD_ATTRIB_SMD or not p.IsOnLayer(k.F_Mask):continue
            # Conservative rectangular solder-land test including the drilled radius.
            bb=p.GetBoundingBox();bb.Inflate(t.GetDrillValue()//2)
            hit=bb.Contains(t.GetPosition())
            if p.GetShape()==k.PAD_SHAPE_CIRCLE:
                v=t.GetPosition();c=p.GetPosition();hit=math.hypot(v.x-c.x,v.y-c.y)<(p.GetSize().x+t.GetDrillValue())/2
            if hit:viapad.append({'via':xy(t.GetPosition()),'net':n,'ref':padrefs[p.m_Uuid.AsString()],'pad':p.GetNumber()})
    else:
        d['length_mm']+=k.ToMM(t.GetLength());w=k.ToMM(t.GetWidth());d['min_width_mm']=min(d['min_width_mm'] or w,w);d['layers'].add(b.GetLayerName(t.GetLayer()))
        key=str(round(w,4));d['length_by_width_mm'][key]=d['length_by_width_mm'].get(key,0)+k.ToMM(t.GetLength())
for d in metrics.values():
    d['length_mm']=round(d['length_mm'],3);d['layers']=sorted(d['layers'])
    d['length_by_width_mm']={w:round(length,3) for w,length in d['length_by_width_mm'].items()}
missing=[];models=Path('C:/Program Files/KiCad/10.0/share/kicad/3dmodels')
for f in fps:
    for m in f.Models():
        name=m.m_Filename;path=Path(name.replace('${KICAD10_3DMODEL_DIR}',str(models)).replace('${KIPRJMOD}',str(ROOT)))
        if not path.exists():missing.append({'ref':f.GetReference(),'model':name})
paste={}
for f in fps:
    if f.GetReference() not in ['U2','U3','U9','U10']:continue
    windows=[p for p in f.Pads() if not p.GetNumber() and p.IsOnLayer(k.F_Paste)]
    for i,p in enumerate(windows):
        for q in windows[i+1:]:assert not p.GetBoundingBox().Intersects(q.GetBoundingBox()),'Overlapping EP paste windows'
    paste[f.GetReference()]={'window_count':len(windows),'area_mm2':sum(k.ToMM(p.GetSize().x)*k.ToMM(p.GetSize().y) for p in windows)}
assert paste['U9']['window_count']==4 and abs(paste['U9']['area_mm2']-7.84)<.001
assert not viapad and not missing
drills=collections.Counter()
for t in tracks:
    if isinstance(t,k.PCB_VIA):drills['plated']+=1
for p in pads:
    if p.GetDrillSize().x>0:drills['nonplated' if p.GetAttribute()==k.PAD_ATTRIB_NPTH else 'plated']+=1
byref={f.GetReference():f for f in fps}
access={}
for ref in ['SW1','SW2']:
    center=byref[ref].GetPosition(); cx=k.ToMM(center.x);cy=k.ToMM(center.y)
    conflicts=[]
    for f in fps:
        if f.GetReference()==ref:continue
        shapes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==k.F_CrtYd]
        if not shapes:continue
        x1=min(k.ToMM(g.GetLeft()) for g in shapes);x2=max(k.ToMM(g.GetRight()) for g in shapes)
        y1=min(k.ToMM(g.GetTop()) for g in shapes);y2=max(k.ToMM(g.GetBottom()) for g in shapes)
        distance=math.hypot(max(x1-cx,0,cx-x2),max(y1-cy,0,cy-y2))
        if distance<7:conflicts.append(f.GetReference())
    assert not conflicts,(ref,conflicts)
    access[ref]={'center_mm':xy(center),'finger_radius_mm':7,'other_courtyard_conflicts':conflicts}
for ref in ['J9','J12','J14']:assert k.ToMM(byref[ref].GetPosition().x)<60
for ref in ['J10','J13','J15']:assert k.ToMM(byref[ref].GetPosition().x)>140
for ref in ['J1','J2','J3','J4','J19']:assert k.ToMM(byref[ref].GetPosition().y)==145
for ref in ['J22','J23']:assert not byref[ref].IsDNP()
report={'status':'DRAFT; geometry checks only','copper_layers':b.GetCopperLayerCount(),'footprints':len(fps),'outline_mm':[100,100],'mounting_holes':{f.GetReference():xy(f.GetPosition()) for f in fps if f.GetReference().startswith('H')},'minimum_drill_mm':min(k.ToMM(t.GetDrillValue()) for t in tracks if isinstance(t,k.PCB_VIA)),'native_drill_counts':dict(drills),'via_solder_land_intersections':viapad,'missing_3d_model_paths':missing,'exposed_pad_paste':paste,'nets':metrics}
report['button_access']=access
output=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'review/PCB_Geometry.json'
output.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='nets'},indent=2))
print(json.dumps({n:d for n,d in metrics.items() if 'USB' in n},indent=2))
