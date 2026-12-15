"""One reviewed mechanical revision; preserves a complete prior v0.4 snapshot.

Requires --apply and KiCad Python. Never touches v0.3 or root v0.2.
"""
from pathlib import Path
import sys,zipfile,csv,json
import pcbnew as k
from build_schematic import psex,sx,one,children,Atom
if '--apply' not in sys.argv:raise SystemExit('Review script, then pass --apply once.')
R=Path(__file__).resolve().parents[1]/'v0.4';T=R.parents[1]/'tmp/v04-research'
snapshot=R.parent/'v0.4_history/Before_PAD_FIT2.zip';snapshot.parent.mkdir(exist_ok=True)
if snapshot.exists():
    with zipfile.ZipFile(snapshot) as z:
        if z.read('Robot_V1.kicad_pcb')!=(R/'Robot_V1.kicad_pcb').read_bytes():
            raise SystemExit('Snapshot differs; do not repeat mechanical placement.')
else:
    with zipfile.ZipFile(snapshot,'w',zipfile.ZIP_DEFLATED) as z:
        for p in R.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(R))
mm=k.FromMM
def v(x,y):return k.VECTOR2I(mm(x),mm(y))
b=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'));fs={f.GetReference():f for f in b.GetFootprints()}
for z in b.Zones():z.UnFill()
old_objects=[]
replacements={'PS1':('DFR0570_REV4_01_PhotoFit_SMD',180),'PS2':('DFR0753_CK1408_V2_PhotoFit_SMD',0)}
for ref,(name,angle) in replacements.items():
    old=fs[ref];f=k.FootprintLoad(str(R/'Robot_V1.pretty'),name)
    f.SetFPID(k.LIB_ID('Robot_V1',name));f.SetReference(ref);f.SetValue(old.GetValue())
    f.SetPath(old.GetPath());f.SetPosition(old.GetPosition());f.SetOrientationDegrees(angle)
    nets={p.GetNumber():p.GetNet() for p in old.Pads() if p.GetNumber()}
    for p in f.Pads():p.SetNet(nets[p.GetNumber()]);p.SetLocalZoneConnection(k.ZONE_CONNECTION_THERMAL)
    b.Remove(old);old_objects.append(old);b.Add(f);fs[ref]=f
moves={'J14':(54,81,0),'J15':(186,68,0),'J17':(110,55,90),'J18':(165,55,90),'J20':(128,79,90)}
affected=set()
for ref,(x,y,ang) in moves.items():
    f=fs[ref];affected.update(p.GetNetname() for p in f.Pads() if p.GetNetname() not in ['GND','+3V3',''])
    f.SetPosition(v(x,y));f.SetOrientationDegrees(ang)
# Under-module keepouts isolate unverified exposed thermal/corner metal. Leave
# electrical lands accessible at the module edges. No main-board holes/pegs.
rects=[(120.8,142.8,137.2,159.2),(153.05,146.1,177.95,163.2)]
for i,(x1,y1,x2,y2) in enumerate(rects):
    z=k.ZONE(b);z.SetIsRuleArea(True);z.SetLayer(k.F_Cu);z.SetZoneName('PS%d_UNDERSIDE_ISOLATION'%(i+1))
    z.SetDoNotAllowZoneFills(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowPads(False)
    o=z.Outline();o.NewOutline()
    for x,y in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]:o.Append(mm(x),mm(y))
    b.Add(z)
newpads=[p for ref in list(moves)+list(replacements) for p in fs[ref].Pads()]
removed=[]
for t in list(b.GetTracks()):
    isvia=isinstance(t,k.PCB_VIA);delete=t.GetNetname() in affected
    if isvia or t.GetLayer()==k.F_Cu:
        shape=t.GetEffectiveShape(k.F_Cu)
        delete|=any(shape.Collide(p.GetEffectiveShape(k.F_Cu),mm(.21)) for p in newpads if p.GetNetname()!=t.GetNetname())
        for x1,y1,x2,y2 in rects:
            poly=k.SHAPE_RECT(v(x1,y1),mm(x2-x1),mm(y2-y1))
            if shape.Collide(poly,mm(.22)):delete=True
    if delete:removed.append(t);b.Remove(t)
# Existing routes stay fixed while only the affected connections are rerouted.
for t in b.GetTracks():t.SetLocked(True)
for d in list(b.GetDrawings()):
    if isinstance(d,k.PCB_TEXT):
        s=d.GetText()
        if 'CRADLE' in s or 'MODULE' in s or 'UWB' in s or 'ToF' in s or 'TOF' in s or 'DEBUG' in s:
            b.Remove(d);old_objects.append(d)
labels=[('UWB LEFT',58,94.5),('UWB RIGHT',179,84),('TOF FRONT L',119,51.8),('TOF FRONT R',173,51.8),('UART DEBUG',133,83),('3V3 DIRECT SOLDER',129,163),('5V DIRECT SOLDER',165.5,166)]
for text,x,y in labels:
    t=k.PCB_TEXT(b);t.SetText(text);t.SetPosition(v(x,y));t.SetLayer(k.F_SilkS);t.SetTextSize(v(.85,.85));t.SetTextThickness(mm(.13));b.Add(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
# Keep schematic placement and formatting; update only the two instance lines.
p=R/'V04_01_Power.kicad_sch';lines=p.read_text().splitlines()
for i,line in enumerate(lines):
    if line.startswith('(symbol ') and '(property "Reference" "PS' in line:
        s=psex(line);props={p[1]:p for p in children(s,'property')};ref=props['Reference'][2]
        props['Footprint'][2]='Robot_V1:'+replacements[ref][0];lines[i]=sx(s)
    if 'insulated board-mounted cradles' in line:lines[i]=line.replace('insulated board-mounted cradles, short soldered leads, NOT direct-fit module pads.','direct-solder photo-derived lands; print PAD-FIT2 coupons before fabrication.')
p.write_text('\n'.join(lines)+'\n')
rows=list(csv.DictReader((R/'BOM.csv').open(encoding='utf-8-sig')))
for r in rows:
    if r['Reference'] in replacements:r['Footprint']='Robot_V1:'+replacements[r['Reference']][0]
with (R/'BOM.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(R/'review/Mechanical_Revision.json').write_text(json.dumps({'revision':'PAD-FIT2','snapshot':str(snapshot),'header_moves':moves,'photo_footprints':replacements,'removed_track_objects':len(removed),'rerouted_nets':sorted(affected),'fit_status':'User print check pending'},indent=2)+'\n')
print('Mechanical revision applied;',len(removed),'old track objects removed. Routing and DRC required.')
