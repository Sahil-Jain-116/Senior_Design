"""Resolve documented routing artifacts in the directional working board."""
from pathlib import Path
import json
import pcbnew as k

BASE=Path(__file__).resolve().parents[2]/'temp/pcb-v03-directional'
b=k.LoadBoard(str(BASE/'routed.kicad_pcb'))
tracks=list(b.GetTracks());fps={f.GetReference():f for f in b.GetFootprints()}
drc=json.loads((BASE/'routed-drc.json').read_text())
remove={i['uuid'] for v in drc['violations'] if v['type'] in ('track_dangling','via_dangling') for i in v['items']}
for t in tracks:
    if t.m_Uuid.AsString() in remove:b.Remove(t)
    elif not isinstance(t,k.PCB_VIA) and t.GetWidth()<k.FromMM(.16):t.SetWidth(k.FromMM(.16))
for ref,pin in [('J23','2'),('C1','2'),('J12','2')]:
    for pad in fps[ref].Pads():
        if pad.GetNumber()==pin:
            pad.SetLocalThermalSpokeWidthOverride(k.FromMM(.25));pad.SetThermalGap(k.FromMM(.2))
for pad in fps['U4'].Pads():
    if pad.GetNumber()=='4':pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
drawings=list(b.GetDrawings())
for d in drawings:
    if not isinstance(d,k.PCB_TEXT):continue
    if d.GetText()=='ROBOT V1 v0.3 / TEAM 55':
        d.SetText('ROBOT V1 v0.3 / T55');d.SetTextSize(k.VECTOR2I(k.FromMM(.8),k.FromMM(.8)))
        d.SetPosition(k.VECTOR2I(k.FromMM(77),k.FromMM(78)))
    if d.GetText()=='DRAFT - DO NOT FABRICATE':
        d.SetText('DRAFT\nDO NOT FABRICATE');d.SetPosition(k.VECTOR2I(k.FromMM(65),k.FromMM(101)))
    if d.GetText()=='UWB RIGHT':d.SetPosition(k.VECTOR2I(k.FromMM(143),k.FromMM(88)))
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard(str(BASE/'adjusted.kicad_pcb'),b)
print('Removed three dangling route artifacts, restored 0.16mm necks and adjusted ground thermals.')
