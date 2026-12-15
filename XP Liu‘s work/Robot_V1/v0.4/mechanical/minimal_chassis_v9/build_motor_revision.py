"""Build a strap-retained M09 base from the preserved M08 BRep export.

This is an offline STEP/STL revision, not a saved Fusion timeline. The companion
Fusion script recreates the changes as named features when desktop access returns.
"""
from pathlib import Path
import json, hashlib
import cadquery as cq
import trimesh

P=Path(__file__).parent
OLD=P.parent/'minimal_chassis_v8'
for folder in ['stl_print_oriented','stl_assembly','fit_trials']:
    (P/folder).mkdir(exist_ok=True)

def box(x0,x1,y0,y1,z0,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))

solids=cq.importers.importStep(str(OLD/'ECE445_M08_fit_revision.step')).solids().vals()
base=next(s for s in solids if abs(s.BoundingBox().zmax-57.1)<.01 and s.BoundingBox().xlen>230)
shell=next(s for s in solids if abs(s.BoundingBox().zmax-78)<.01 and s.BoundingBox().xlen>230)
original_volume=base.Volume()
for side in [-1,1]:
    cx=127+side*60
    seat=7.3 if side>0 else 7.5
    # Remove all four tall hooks; retain the solid load-bearing seat below them.
    for cy in [117,142]:
        for a,b in [(-12.6,-8.4),(8.4,12.6)]:
            base=base.cut(box(cx+a,cx+b,cy-3.1,cy+3.1,seat,35))
    for a,b in [(-9,-5),(5,9)]:
        base=base.cut(box(cx+a-.01,cx+b+.01,110.79,112.61,3,seat+6.01))
        base=base.fuse(box(cx+a,cx+b,110.8,112.75,3,seat+6))
    for a,b in [(-11.5,-8.7),(8.7,11.5)]:
        base=base.cut(box(cx+a-.01,cx+b+.01,149.99,152.51,3,seat+6.01))
        base=base.fuse(box(cx+a,cx+b,149.85,152.5,3,seat+6))
    # Broad low walls, below the output boss, resist rocking without elastic clips.
    for a,b in [(-12.5,-9.5),(9.5,12.5)]:
        for y0,y1 in [(121,137.5),(145,149.5)]:
            base=base.fuse(box(cx+a,cx+b,y0,y1,seat,seat+4))
    # Feed each tie sideways through the saddle, preserving the flat underside.
    for cy in [117,142]:
        base=base.cut(box(cx-13,cx+13,cy-2.1,cy+2.1,3.4,5.4))

# Local registration lands narrow the original 0.60 mm shell gap to 0.25 mm.
# They are horizontal extensions of the 3 mm floor, not unsupported vertical fins.
lands=[]
for x0,x1 in [(14.65,15.5),(238.5,239.35)]:
    for y0,y1 in [(72,86),(168,195)]:
        land=box(x0,x1,y0,y1,0,3);lands.append(land);base=base.fuse(land)
land=box(80,174,7.65,8.5,0,3);lands.append(land);base=base.fuse(land)
base=base.clean()
assert base.isValid() and len(base.Solids())==1
shell_overlap=base.intersect(shell).Volume()
assert shell_overlap<.01,shell_overlap

# Check the modified base against every solid in the original assembly.
# Existing sensor interference fits are not new errors; compare by volume change.
oldbase=next(s for s in solids if abs(s.BoundingBox().zmax-57.1)<.01 and s.BoundingBox().xlen>230)
new_hits=[];checked=0
bb=base.BoundingBox()
for i,s in enumerate(solids):
    sb=s.BoundingBox()
    if s.isSame(oldbase):continue
    if any(min(a,b)-max(c,d)<.002 for a,b,c,d in [(bb.xmax,sb.xmax,bb.xmin,sb.xmin),(bb.ymax,sb.ymax,bb.ymin,sb.ymin),(bb.zmax,sb.zmax,bb.zmin,sb.zmin)]):continue
    # The full converter envelope was intentionally an exclusion in M08 as well.
    if abs(sb.xlen-70)<.01 and abs(sb.ylen-39)<.01 and abs(sb.zlen-32)<.01:continue
    oldv=oldbase.intersect(s).Volume();newv=base.intersect(s).Volume();checked+=1
    if newv-oldv>.02:new_hits.append({'source_solid_index':i,'old_mm3':oldv,'new_mm3':newv,'bounds_mm':[sb.xmin,sb.ymin,sb.zmin,sb.xmax,sb.ymax,sb.zmax]})

name='01_BASE_M09_tie_saddles_shell_registers'
cq.exporters.export(base,str(P/(name+'.step')))
cq.exporters.export(base,str(P/'stl_assembly'/(name+'.stl')),tolerance=.03,angularTolerance=.12)
mesh=trimesh.load_mesh(P/'stl_assembly'/(name+'.stl'))
assert mesh.is_watertight and len(mesh.split())==1
mesh.apply_translation(-mesh.bounds[0]);mesh.export(P/'stl_print_oriented'/(name+'.stl'))
trial_rows=[]
for side,cx in [('right',67),('left',187)]:
    trial=base.intersect(box(cx-15,cx+15,108,155,0,36)).clean()
    assert trial.isValid() and len(trial.Solids())==1
    b=trial.BoundingBox();trial=trial.translate((-b.xmin,-b.ymin,-b.zmin))
    path=P/'fit_trials'/f'M09_MOTOR_{side}_tie_fit.stl'
    cq.exporters.export(trial,str(path),tolerance=.03,angularTolerance=.12)
    m=trimesh.load_mesh(path);assert m.is_watertight and len(m.split())==1
    trial_rows.append({'side':side,'dimensions_mm':m.extents.tolist()})
report={'status':'Offline STEP/STL generated; Fusion script not yet executed',
        'base_valid':base.isValid(),'base_single_solid':True,'mesh_watertight':True,
        'old_base_volume_mm3':original_volume,'new_base_volume_mm3':base.Volume(),
        'motor_fore_aft_gap_old_mm':37.4,'motor_fore_aft_gap_new_mm':37.1,
        'front_face_y_mm':112.75,'rear_face_y_mm':149.85,'motor_side_gap_mm':19,
        'tie_channels_per_motor':2,'tie_channel_width_mm':4.2,'tie_channel_height_mm':2,
        'tie_channel_z_mm':[3.4,5.4],'retained_floor_below_channel_mm':3.4,
        'tie_centres_y_mm':[117,142],'intended_tie_width_mm':[2.5,3.6],
        'shell_registration_gap_mm':.25,'shell_overlap_mm3':shell_overlap,
        'brep_pairs_compared_to_M08':checked,'new_or_increased_interferences':new_hits,
        'trials':trial_rows,'source_sha256':hashlib.sha256((OLD/'ECE445_M08_fit_revision.step').read_bytes()).hexdigest(),
        'limits':['Tie head positioned inboard; motor installed before removable battery frame',
                  'Physical tie insertion and printed shrinkage remain untested',
                  'Compact outlines are separate proposals, not applied to this compatible base']}
(P/'revision_check.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2),flush=True)
assert not new_hits,new_hits
