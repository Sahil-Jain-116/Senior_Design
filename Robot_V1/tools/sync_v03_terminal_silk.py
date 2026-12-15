"""Move terminal pin-1 triangles inward; keep the rest of the final geometry."""
from pathlib import Path
from build_schematic import psex,children,one,Atom,sx
ROOT=Path(__file__).resolve().parents[2]
src=ROOT/'temp/pcb-v03-directional/polished.kicad_pcb'
dst=ROOT/'temp/pcb-v03-directional/final.kicad_pcb'
a=psex(src.read_text())
for fp in children(a,'footprint'):
    if 'TerminalBlock_Phoenix' not in fp[1]:continue
    for poly in children(fp,'fp_poly'):
        if one(poly,'layer')[1]=='F.SilkS':
            for point in children(one(poly,'pts'),'xy'):point[2]=Atom(str(float(point[2])-1))
    ref=next(p for p in children(fp,'property') if p[1]=='Reference')
    if ref[2]=='J1':
        ref.append(psex('(hide yes)'))
for t in children(a,'gr_text'):
    if t[1]=='BATT':
        t[1]='J1 BATT';one(t,'at')[1:3]=[Atom('60'),Atom('138.5')]
dst.write_text(sx(a)+'\n')
print(dst)
