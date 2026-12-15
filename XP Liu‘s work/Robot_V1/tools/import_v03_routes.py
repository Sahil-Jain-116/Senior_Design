"""Import an inspected router session into a temporary board for DRC iteration."""
from pathlib import Path
import pcbnew as k
import sys
ROOT=Path(__file__).resolve().parents[1]/'v0.3'
TMP=ROOT.parents[1]/'temp'/'pcb-v03'
seed=Path(sys.argv[1]) if len(sys.argv)>1 else TMP/'seed.kicad_pcb'
ses=Path(sys.argv[2]) if len(sys.argv)>2 else TMP/'route.ses'
out=Path(sys.argv[3]) if len(sys.argv)>3 else TMP/'routed.kicad_pcb'
b=k.LoadBoard(str(seed));assert k.ImportSpecctraSES(b,str(ses))
def v(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
for z in list(b.Zones()):
    if not z.GetIsRuleArea():b.Remove(z)
for layer in [k.F_Cu,k.B_Cu]:
    z=k.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet('GND'));z.SetLocalClearance(k.FromMM(.2))
    z.SetThermalReliefGap(k.FromMM(.25));z.SetThermalReliefSpokeWidth(k.FromMM(.35));z.SetMinThickness(k.FromMM(.2))
    z.SetPadConnection(k.ZONE_CONNECTION_THERMAL)
    po=z.Outline();po.NewOutline()
    for x,y in [(50.5,50.5),(149.5,50.5),(149.5,149.5),(50.5,149.5)]:po.Append(k.FromMM(x),k.FromMM(y))
    b.Add(z)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(out),b)
print(out)
