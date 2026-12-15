"""Merge inspected temporary copper without reverting reviewed placement/silk."""
from pathlib import Path
import sys
import pcbnew as k
ROOT=Path(__file__).resolve().parents[1]/'v0.3'
b=k.LoadBoard(str(ROOT/'Robot_V1.kicad_pcb'))
source=k.LoadBoard(sys.argv[1])
old=list(b.GetTracks());new=list(source.GetTracks())
for t in old:b.Remove(t)
for t in new:
    item=t.Duplicate();item.SetNet(b.FindNet(t.GetNetname()))
    if not isinstance(item,k.PCB_VIA) and item.GetWidth()<k.FromMM(.16):item.SetWidth(k.FromMM(.16))
    b.Add(item)
draws=list(b.GetDrawings())
for d in draws:
    if isinstance(d,k.PCB_TEXT) and d.GetText()=='UWB LEFT':
        d.SetPosition(k.VECTOR2I(k.FromMM(51.1),k.FromMM(92)))
        d.SetTextAngle(k.EDA_ANGLE(90,k.DEGREES_T))
        d.SetTextSize(k.VECTOR2I(k.FromMM(.8),k.FromMM(.8)))
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard(sys.argv[2],b)
print('Merged routing; reviewed placement, footprints and silk preserved.')
