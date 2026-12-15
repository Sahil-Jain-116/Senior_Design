"""Add a clearly approximate package-envelope preview for the custom watchdog."""
from pathlib import Path
from build_schematic import psex, sx, children, one
root=Path(__file__).resolve().parents[1]/'v0.3'
folder=root/'Robot_V1.3dshapes';folder.mkdir(exist_ok=True)
s=['#VRML V2.0 utf8','# Approximate TI DRB0008A envelope, not a manufacturer mechanical model.',
   'Transform { scale 0.393700787 0.393700787 0.393700787 children [',
   'Transform { translation 0 0 0.50 children [ Shape { appearance Appearance { material Material { diffuseColor 0.12 0.12 0.13 } } geometry Box { size 3 3 0.90 } } ] }']
for x in [-1.4,1.4]:
    for y in [-.975,-.325,.325,.975]:s.append(f'Transform {{ translation {x} {y} 0.06 children [ Shape {{ appearance Appearance {{ material Material {{ diffuseColor 0.72 0.72 0.72 }} }} geometry Box {{ size 0.6 0.31 0.12 }} }} ] }}')
s.extend(['Transform { translation -0.95 0.95 0.957 children [ Shape { appearance Appearance { material Material { diffuseColor 0.8 0.8 0.8 } } geometry Sphere { radius 0.12 } } ] }','] }'])
(folder/'TPS3431_DRB0008A_Envelope.wrl').write_text('\n'.join(s)+'\n')
model=psex('(model "${KIPRJMOD}/Robot_V1.3dshapes/TPS3431_DRB0008A_Envelope.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
fp=root/'Robot_V1.pretty/TPS3431_DRB0008A.kicad_mod';a=psex(fp.read_text());a[:]=[x for x in a if not isinstance(x,list) or x[0]!='model'];a.append(model);fp.write_text(sx(a)+'\n')
pcb=root/'Robot_V1.kicad_pcb';a=psex(pcb.read_text())
for f in children(a,'footprint'):
    if any(x[1:3]==['Reference','U10'] for x in children(f,'property')):
        f[:]=[x for x in f if not isinstance(x,list) or x[0]!='model'];f.append(model)
pcb.write_text(sx(a)+'\n')
print('Approximate watchdog preview model added to local library and board')
