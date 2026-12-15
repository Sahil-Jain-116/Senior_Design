"""Build photo-derived SMD lands and raised-pad print coupons from one data set.

User requested photo metrology, then supplied 22 x 16 and 24.5 x 20 mm outlines.
No locating pegs: the user selected direct soldering. This script creates only
footprint candidates and mechanical files, never rewrites the routed PCB.
Requires numpy, manifold3d and trimesh; --deps can point to a local install.
"""
from pathlib import Path
import argparse,json,sys
p=argparse.ArgumentParser();p.add_argument('--deps');p.add_argument('--parameters');p.add_argument('--output');p.add_argument('--mechanical-only',action='store_true');a=p.parse_args()
if a.deps:sys.path.insert(0,a.deps)
import numpy as np, manifold3d as m, trimesh

R=Path(__file__).resolve().parents[1]/'v0.4'
M=Path(a.output) if a.output else R/'mechanical/pad_fit';M.mkdir(parents=True,exist_ok=True)
cfg=json.loads(Path(a.parameters or M/'Pad_Fit_Parameters.json').read_text())
base=cfg.get('coupon_base_thickness_mm',1.6);relief=cfg.get('pad_relief_mm',.4)
def box(w,d,h,x=0,y=0,z=0):return m.Manifold.cube((w,d,h)).translate((x,y,z))
def export(shape,path):
    mesh=shape.to_mesh();t=trimesh.Trimesh(vertices=mesh.vert_properties[:,:3],faces=mesh.tri_verts,process=True)
    assert t.is_watertight and t.is_winding_consistent and t.volume>0
    t.export(path)
    return dict(file=path.name,watertight=bool(t.is_watertight),consistent_winding=bool(t.is_winding_consistent),bounds_mm=t.bounds.tolist(),volume_mm3=float(t.volume))
def digit(n,x,y,z):
    # Robust 0.45mm-wide raised segments; 1.8 x 3mm character envelope.
    rects={'a':(0,0,1.8,.45),'b':(1.35,0,.45,1.5),'c':(1.35,1.5,.45,1.5),'d':(0,2.55,1.8,.45),'e':(0,1.5,.45,1.5),'f':(0,0,.45,1.5),'g':(0,1.275,1.8,.45)}
    segments={'1':'bc','2':'abged','3':'abgcd','4':'fgbc'}[n];s=m.Manifold()
    for c in segments:
        xx,yy,w,d=rects[c];s+=box(w,d,.5,x+xx,y+yy,z)
    return s
reports=[]
for mod in cfg['modules']:
    name=mod['name']+'_PhotoFit_SMD';w=mod['width'];d=mod['depth']
    # CAD coordinates are component-side top view, mirrored from bottom photos.
    head=f'''(footprint "{name}" (version 20260206) (generator "pcbnew")
 (layer "F.Cu") (descr "Photo-estimated direct solder land pattern; physical fit pending. No pin headers. Module underside thermal metal intentionally isolated.")
 (attr smd)
 (property "Reference" "REF**" (at 0 {-d/2-5.5} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))
 (property "Value" "{name}" (at 0 {d/2+3} 0) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))
 (fp_rect (start {-w/2} {-d/2}) (end {w/2} {d/2}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))
 (fp_rect (start {-w/2-2.1} {-d/2-2.1}) (end {w/2+2.1} {d/2+2.1}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))
'''
    # Silkscreen segments stay clear of large module lands.
    if name.startswith('DFR0570'):
        for yy in [-d/2,d/2]:head+=f'(fp_line (start -6 {yy}) (end 6 {yy}) (stroke (width .12) (type default)) (layer "F.SilkS"))\n'
    else:
        for xx in [-w/2,w/2]:
            end=d/2-3.5 if xx>0 and any(not p['pin'] for p in mod['pads']) else d/2
            head+=f'(fp_line (start {xx} {-d/2+4}) (end {xx} {end}) (stroke (width .12) (type default)) (layer "F.SilkS"))\n'
    for pad in mod['pads']:
        x=pad['x']-w/2;y=pad['y']-d/2
        # No F.Paste: hand-solder the power modules after the small-part reflow.
        head+=f'(pad "{pad["pin"]}" smd roundrect (at {x:.3f} {y:.3f}) (size {pad["w"]} {pad["h"]}) (layers "F.Cu" "F.Mask") (roundrect_rratio .08))\n'
    if not a.mechanical_only:(R/'Robot_V1.pretty'/f'{name}.kicad_mod').write_text(head+')\n')
    x0=y0=6;plate=box(w+12,d+12,base)
    # Engraved outline is a reference, never a locating wall or peg.
    ring=box(w+.5,d+.5,.22,x0-.25,y0-.25,base-.2)-box(w-.5,d-.5,.24,x0+.25,y0+.25,base-.21)
    plate-=ring
    for pad in mod['pads']:
        plate+=box(pad['w'],pad['h'],relief+.1,x0+pad['x']-pad['w']/2,y0+pad['y']-pad['h']/2,base-.1)
        lx=x0+pad['x']-.9
        ly=y0-5 if pad['y']<d/2 else y0+d+1.6
        if pad['pin']:plate+=digit(pad['pin'],lx,ly,base-.1)
    # KiCad/image coordinates have Y down; printable top-view coordinates have
    # Y up. Convert the ENTIRE coupon, including glyphs, exactly once. Without
    # this conversion both the pad pattern and the digits are mirrored.
    plate=plate.mirror((0,1,0)).translate((0,d+12,0))
    out=M/f'{mod["name"]}_Raised_Pads_NO_PEGS.stl';rep=export(plate,out)
    rep.update(module_outline_mm=[w,d],base_thickness_mm=base,pad_relief_mm=relief,locating_pegs=0,pad_count=len(mod['pads']),status='Photo-derived fit coupon; not physically validated')
    reports.append(rep)
    scad=['// Units mm. Raised pad test coupon; no locating pegs.',f'// Module {w} x {d}; photo-derived pad geometry.', '// CAD Y-down to printable Y-up; STL additionally includes raised digits.',f'translate([0,{d+12},0]) mirror([0,1,0]) union() {{',f'difference() {{ cube([{w+12},{d+12},{base}]); translate([5.75,5.75,{base-.2}]) difference() {{ cube([{w+.5},{d+.5},.3]); translate([.5,.5,-.1]) cube([{w-.5},{d-.5},.5]); }} }}']
    for pad in mod['pads']:scad.append(f'translate([{x0+pad["x"]-pad["w"]/2},{y0+pad["y"]-pad["h"]/2},{base}]) cube([{pad["w"]},{pad["h"]},{relief}]);')
    scad.append('}');out.with_suffix('.scad').write_text('\n'.join(scad)+'\n')
reports.append(export(box(20,20,2),M/'Calibration_20x20x2_mm.stl'))
(M/'Mesh_Checks.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(reports,indent=2))
