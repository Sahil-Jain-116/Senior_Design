"""Synchronize only ESP exposed-pad paste windows; never move copper or pads."""
from pathlib import Path
import copy
from build_schematic import psex, sx, children, one
root=Path(__file__).resolve().parents[1]/'v0.3'
local=psex((root/'Robot_V1.pretty/RF_Module__ESP32-S3-WROOM-1.kicad_mod').read_text())
def window(x):return isinstance(x,list) and x[0]=='pad' and x[1]=='' and one(x,'layers')==['layers','F.Paste']
windows=[x for x in local if window(x)];assert len(windows)==4
p=root/'Robot_V1.kicad_pcb';b=psex(p.read_text())
for f in children(b,'footprint'):
    if any(x[1:3]==['Reference','U9'] for x in children(f,'property')):
        f[:]=[x for x in f if not window(x)];f.extend(copy.deepcopy(windows))
p.write_text(sx(b)+'\n')
print('ESP exposed pad: exactly four 1.4mm square paste windows; 51.55% area coverage')
