"""Create millimetre STL outline gauges; never infer electrical land patterns.

Requires numpy, manifold3d and trimesh. Optionally pass --deps PATH to a local
dependency directory. Inputs are in v0.4/mechanical/Fit_Parameters.json.
"""
from pathlib import Path
import argparse,json,sys
p=argparse.ArgumentParser();p.add_argument('--deps');a=p.parse_args()
if a.deps:sys.path.insert(0,a.deps)
import numpy as np
import manifold3d as m
import trimesh

R=Path(__file__).resolve().parents[1]/'v0.4/mechanical'
cfg=json.loads((R/'Fit_Parameters.json').read_text())
def box(size,xyz=(0,0,0)):return m.Manifold.cube(size).translate(xyz)
reports=[]
for i,mod in enumerate(cfg['modules']):
    c=cfg['frame_clearance_per_side'];wall=cfg['frame_wall'];h=cfg['frame_height']
    iw=mod['width']+2*c;idepth=mod['depth']+2*c
    ow=iw+2*wall;od=idepth+2*wall
    shape=box((ow,od,h))-box((iw,idepth,h+2),(wall,wall,-1))
    # One/two shallow grooves identify 3.3V/5V without small unsupported text.
    for n in range(i+1):
        shape-=box((.8,1.1,.65),(3+n*2,od-1.1,h-.65))
    # A flat orientation tab outside the frame does not change its inner opening.
    shape+=box((6,3,h),(ow/2-3,od,0))
    mesh=shape.to_mesh();t=trimesh.Trimesh(vertices=mesh.vert_properties[:,:3],faces=mesh.tri_verts,process=True)
    assert t.is_watertight and t.is_winding_consistent and t.volume>0
    fn=f'{mod["name"]}_Outline_Gauge_DRAFT1.stl';t.export(R/fn)
    reports.append(dict(file=fn,watertight=bool(t.is_watertight),volume_mm3=float(t.volume),bounds_mm=t.bounds.tolist(),inner_opening_mm=[iw,idepth],nominal_module_mm=[mod['width'],mod['depth']],pad_fit_verified=False,source=mod['dimension_source']))
    # Companion editable OpenSCAD source uses exactly the same dimensions.
    scad=f'''// Outline fit ONLY. Electrical pad positions are unknown.
// {mod['dimension_source']}
// Units: mm. Print at 100 percent, flat on z=0, without supports.
outer=[{ow}, {od}, {h}];
inner=[{iw}, {idepth}, {h+2}];
difference() {{
  union() {{ cube(outer); translate([{ow/2-3},{od},0]) cube([6,3,{h}]); }}
  translate([{wall},{wall},-1]) cube(inner);
  for (n=[0:{i}]) translate([3+n*2,{od-1.1},{h-.65}]) cube([.8,1.1,.65]);
}}
'''
    (R/fn.replace('.stl','.scad')).write_text(scad)
cal=box((20,20,2));mesh=cal.to_mesh();t=trimesh.Trimesh(vertices=mesh.vert_properties[:,:3],faces=mesh.tri_verts,process=True)
t.export(R/'Calibration_20x20x2_mm.stl')
reports.append(dict(file='Calibration_20x20x2_mm.stl',watertight=bool(t.is_watertight),bounds_mm=t.bounds.tolist(),volume_mm3=float(t.volume)))
(R/'Mesh_Checks.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(reports,indent=2))
