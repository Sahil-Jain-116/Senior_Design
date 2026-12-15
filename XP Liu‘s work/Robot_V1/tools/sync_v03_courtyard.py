"""Synchronize the reviewed U4 courtyard without changing routed copper."""
from pathlib import Path
import copy, sys
from build_schematic import psex, sx, one, children
root=Path(__file__).resolve().parents[1]/'v0.3'
p=Path(sys.argv[1]);board=psex(p.read_text())
for f in children(board,'footprint'):
    ref=next(x[2] for x in children(f,'property') if x[1]=='Reference')
    if ref!='U4':continue
    local=psex((root/'Robot_V1.pretty'/(f[1].split(':')[1]+'.kicad_mod')).read_text())
    def courtyard(x):return isinstance(x,list) and str(x[0]).startswith('fp_') and one(x,'layer')==['layer','F.CrtYd']
    f[:]=[x for x in f if not courtyard(x)]
    f.extend(copy.deepcopy(x) for x in local if courtyard(x))
p.write_text(sx(board)+'\n')
print('U4 courtyard synchronized; copper and pads preserved')
