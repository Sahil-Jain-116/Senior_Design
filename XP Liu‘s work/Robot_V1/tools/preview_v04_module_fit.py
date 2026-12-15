"""Render dimensioned fit geometry and printable meshes without modifying photos."""
from pathlib import Path
import sys,json,math,zipfile,argparse
import numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('--directory');a=p.parse_args()
R=Path(__file__).resolve().parents[1]/'v0.4';M=Path(a.directory) if a.directory else R/'mechanical/pad_fit'
sys.path.insert(0,str(R.parents[1]/'tmp/v04-research/python-libs'))
import trimesh
cfg=json.loads((M/'Pad_Fit_Parameters.json').read_text())
base=cfg.get('coupon_base_thickness_mm',1.6);relief=cfg.get('pad_relief_mm',.4)
fontpath='C:/Windows/Fonts/arial.ttf'
def font(s):return ImageFont.truetype(fontpath,s)
im=Image.new('RGB',(1700,1150),'#f3f5f7');dr=ImageDraw.Draw(im)
dr.text((55,30),'POWER MODULE PAD FIT  /  NO PEGS',font=font(36),fill='#122332')
dr.text((55,80),'Component-side view  |  Photo-derived locations  |  Millimeters, print at 100%',font=font(23),fill='#40566b')
for i,mod in enumerate(cfg['modules']):
    ox=60+i*840;oy=170;s=21;w=mod['width'];d=mod['depth']
    dr.text((ox,125),mod['name'].replace('_',' '),font=font(25),fill='#122332')
    base_rect=(ox,oy,ox+(w+12)*s,oy+(d+12)*s)
    dr.rounded_rectangle(base_rect,radius=12,fill='#d7e2e9',outline='#71899a',width=2)
    bx=ox+6*s;by=oy+6*s
    dr.rectangle((bx,by,bx+w*s,by+d*s),outline='#536d7e',width=3)
    dr.text((bx+15,by+d*s/2-16),f'{w:g} x {d:g} mm',font=font(25),fill='#536d7e')
    for p in mod['pads']:
        x=bx+p['x']*s;y=by+p['y']*s
        dr.rounded_rectangle((x-p['w']*s/2,y-p['h']*s/2,x+p['w']*s/2,y+p['h']*s/2),radius=4,fill='#e7ae4e',outline='#82591d',width=2)
        label=p['pin']+' '+p['net'].replace('_',' ')
        ly=oy+22 if p['y']<d/2 else by+d*s+38
        if i==1 and p['pin']=='4':ly+=28
        dr.text((x,ly),label,font=font(17),fill='#182d3d',anchor='mm')
    dr.text((ox,oy+(d+12)*s+16),f'Solid raised pads: +{relief:g} mm  |  Base: {base:g} mm',font=font(20),fill='#40566b')
    dr.text((ox,oy+(d+12)*s+46),'No locator pegs, no printed pin holes.',font=font(20),fill='#40566b')
dr.text((55,995),'Place the REAL MODULE component-side up; match its underside gold lands to the raised pads.',font=font(25),fill='#122332')
dr.text((55,1040),'Print relief is exaggerated for fit checking. The production PCB uses ordinary flat copper lands.',font=font(22),fill='#40566b')
dr.text((55,1080),'Photo measurement allowance: approximately +/-0.3 mm. Physical fit is still awaiting your test.',font=font(22),fill='#40566b')
im.save(M/'Pad_Map_Top_View.png')
# Render the actual STL triangles with an orthographic camera.
im=Image.new('RGB',(1600,800),'#f3f5f7');dr=ImageDraw.Draw(im)
dr.text((45,30),'PRINTABLE FIT SAMPLES  /  ACTUAL STL GEOMETRY',font=font(32),fill='#122332')
for i,mod in enumerate(cfg['modules']):
    mesh=trimesh.load(M/(mod['name']+'_Raised_Pads_NO_PEGS.stl'))
    vv=np.asarray(mesh.vertices);faces=np.asarray(mesh.faces)
    vx=vv[:,0]+vv[:,1]*.32;vy=-vv[:,1]*.7-vv[:,2]*2.5
    scale=14.7;xx=(vx-vx.min())*scale+55+i*800;yy=(vy-vy.min())*scale+200
    depth=vv@np.array([.8,-2.5,.7]);zbuf=np.full((800,1600),-np.inf);pixels=np.array(im)
    for j in range(len(faces)):
        f=faces[j];z=vv[f,2].mean();normal=mesh.face_normals[j]
        if normal[2]>.7:color='#e7ae4e' if z>base+.2 else '#c4d5e0'
        elif normal[1]<-.1:color='#758d9e'
        else:color='#a3bac9'
        a,b,c=np.array([[xx[k],yy[k]] for k in f]);xmin=max(0,int(min(a[0],b[0],c[0])));xmax=min(1599,int(max(a[0],b[0],c[0]))+1);ymin=max(0,int(min(a[1],b[1],c[1])));ymax=min(799,int(max(a[1],b[1],c[1]))+1)
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-8:continue
        gy,gx=np.mgrid[ymin:ymax+1,xmin:xmax+1];gx=gx+.5;gy=gy+.5
        u=((b[1]-c[1])*(gx-c[0])+(c[0]-b[0])*(gy-c[1]))/den
        v=((c[1]-a[1])*(gx-c[0])+(a[0]-c[0])*(gy-c[1]))/den;w=1-u-v
        zz=u*depth[f[0]]+v*depth[f[1]]+w*depth[f[2]]
        target=zbuf[ymin:ymax+1,xmin:xmax+1];mask=(u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6)&(zz>target)
        target[mask]=zz[mask];pixels[ymin:ymax+1,xmin:xmax+1][mask]=tuple(bytes.fromhex(color[1:]))
    im=Image.fromarray(pixels);dr=ImageDraw.Draw(im)
    dr.text((55+i*800,120),mod['name'].replace('_',' '),font=font(24),fill='#122332')
    dr.text((55+i*800,700),f"{mod['width']+12:g} x {mod['depth']+12:g} x {base+relief:g} mm overall",font=font(23),fill='#40566b')
dr.text((45,755),'Raised pad relief and small pin-number labels only. No posts or retaining walls.',font=font(24),fill='#40566b')
im.save(M/'Raised_Pads_Preview.png')
readme='''PAD-FIT2 / DIRECT-SOLDER POWER MODULE FIT COUPONS
2026-10-22 / units millimeters / no locating pegs

Print these NEW files; the earlier DRAFT1 outline gauges are superseded.
  DFR0570_REV4_01_Raised_Pads_NO_PEGS.stl: red 22 x 16 mm module.
  DFR0753_CK1408_V2_Raised_Pads_NO_PEGS.stl: black 24.5 x 20 mm module.
  Calibration_20x20x2_mm.stl: check slicer/printer scale with a ruler/caliper.

Use 100% scale, flat base on the bed, no supports. A 0.2 mm layer height makes
the 0.4 mm raised lands two layers high. Outer plates are 34 x 28 x 2 mm and
36.5 x 32 x 2 mm. Tiny digits identify pin numbers, not locating posts.

Place each real module COMPONENT-SIDE UP, so its gold underside lands face the
raised lands. Align the module outline with the shallow engraved rectangle.
Check each gold land is covered and a visible pad extension remains outside
the module edge for an iron/solder fillet. Do not force the module over a peg;
there are no pegs. Report any offset by pin number and approximate millimeters.
The red module has plated holes and can also accept pins; the selected main
board connection is four direct-solder lands, with no matching mainboard holes.

These are cold mechanical tests only. The 0.4 mm relief exaggerates copper
thickness for visual/physical checking; actual PCB copper is flat and thin.
Use the provided STL for printing. SCAD is an editable pad-only source (its
geometry matches the pad layout but it omits the STL's raised number labels).

METROLOGY
User supplied red 22 x 16 and black 24.5 x 20 mm board outlines. Red REV4.01
terminal positions come from the user's photograph; black CK1408 V2 positions
come from the sharper matching DFRobot underside photo, checked against the
user photo. Perspective is rectified using four PCB corners; bottom-view
coordinates are mirrored horizontally into component-side top-view CAD.
Photographs are retained unchanged in sources/. Annotated photo maps and
Pad_Fit_Parameters.json preserve the estimates and their origin. Approximately
0.3 mm feature uncertainty is an engineering allowance, not a calibrated bound.
Print validation is required before the direct-solder footprint is released.

ELECTRICAL MAPPING
Red: 1 VIN, 2 input ground, 3 VOUT, 4 output ground.
Black: 1 VIN, 2 and 4 the two labeled GND lands, 3 VOUT.
The black module's separate corner metal and large underside thermal metal
are NOT assigned to ground from appearance. No mainboard exposed pad is placed
under them; the body region has a front-copper and via keepout. Verify that the
real module sits flat without bottom components contacting the main board.
Both footprints omit paste apertures: hand-solder these modules after reflow.

Vendor references:
https://www.dfrobot.com/product-1767.html
https://www.dfrobot.com/product-2162.html
'''
if base<1:
    readme='''PAD-FIT3-THIN / QUICK PRINT / NO LOCATING PEGS
Units: mm. Print at 100% scale, flat base down, no supports, 0.2mm layers.
Base 0.6mm + raised lands 0.4mm = 1.0mm total (five 0.2mm layers).
Red coupon: 34 x 28mm, for the 22 x 16mm DFR0570 REV4.01 module.
Black coupon: 36.5 x 32mm, for the 24.5 x 20mm DFR0753 CK1408 V2 module.
The black coupon now includes its fifth, diagonal mechanical fixing land.
It has no electrical pin number and is not assumed to be ground.

Place the real module component-side up, gold underside down, on the raised
lands. Match the engraved module outline. Check alignment and solder access.
Support the thin coupon on a flat surface during the test; do not bend it.
Pad positions are photo estimates, awaiting your physical fit check.
The relief exaggerates copper thickness and is only for a cold fit test.
Calibration_20x20x2_mm.stl is optional; skip it for the quickest print.
Earlier PAD-FIT2 samples omit the black diagonal pad; use this revision.
'''
if cfg.get('revision','').startswith('PAD-FIT4'):
    readme='''PAD-FIT4-THIN / CORRECTED STL HANDEDNESS
Print at 100%, flat base down, raised lands/numbers up; no supports or mirror.
0.6 mm base + 0.4 mm raised lands = 1.0 mm total, five 0.2 mm layers.
Real modules sit COMPONENT-SIDE UP with underside gold lands facing down.
PAD-FIT3 had mirrored STL coordinates; do not print the older meshes again.
PCB module pad positions/net assignments are unchanged. The user confirmed
module dimensions and PCB pad/voltage mapping; powered testing remains open.
'''
(M/'PRINT_FIRST.txt').write_text(readme)
zipname='Power_Module_PAD_FIT4_THIN.zip' if cfg.get('revision','').startswith('PAD-FIT4') else ('Power_Module_Raised_Pads_PAD_FIT3_THIN.zip' if base<1 else 'Power_Module_Raised_Pads_PAD_FIT2.zip')
with zipfile.ZipFile(M/zipname,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(M.iterdir()):
        if p.suffix in ['.stl','.scad','.png','.txt','.json']:z.write(p,p.name)
print('Rendered STL and pad map; packaged '+cfg['revision']+' coupons.')
