"""Import the v0.4 router session, restore masks and fill ground planes.

Never writes a historical revision. Run once per explicitly reviewed session.
"""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

from pathlib import Path
import sys, math, json
import pcbnew as k
R=Path(__file__).resolve().parents[1]/'v0.4'
TMP=R.parents[1]/'tmp/v04-research'
b=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'))
if '--no-import' not in sys.argv:
    assert k.ImportSpecctraSES(b,str(TMP/'v04.ses'))
mm=k.FromMM
def pt(x,y):return k.VECTOR2I(mm(x),mm(y))
# Restore the explicit openings lost by a SWIG shared-LSET mutation in the
# placement seed. Never mutate a static LSET returned by AllCuMask().
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetAttribute() in [k.PAD_ATTRIB_PTH,k.PAD_ATTRIB_NPTH]:
            m=k.LSET(p.GetLayerSet());m.AddLayer(k.F_Mask);m.AddLayer(k.B_Mask);p.SetLayerSet(m)
    if f.GetReference() in ['PS1','PS2']:
        lib=k.PCB_IO_MGR.FindPlugin(k.PCB_IO_MGR.KICAD_SEXP)
        ff=k.FOOTPRINT(f);ff.SetPosition(pt(0,0));ff.SetOrientationDegrees(0)
        lib.FootprintSave(str(R/'Robot_V1.pretty'),ff)
zones=list(b.Zones())
for z in zones:b.Remove(z)
for layer in [k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu]:
    z=k.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet('GND'));z.SetLocalClearance(mm(.2))
    z.SetThermalReliefGap(mm(.25));z.SetThermalReliefSpokeWidth(mm(.4));z.SetMinThickness(mm(.2))
    z.SetPadConnection(k.ZONE_CONNECTION_THERMAL)
    po=z.Outline();po.NewOutline()
    for x,y in [(50.5,50.5),(189.5,50.5),(189.5,169.5),(50.5,169.5)]:po.Append(mm(x),mm(y))
    b.Add(z)
# The module's antenna extends beyond the north edge. Keep all board copper
# out of its antenna region and preserve a clear volume in the chassis.
z=k.ZONE(b);z.SetIsRuleArea(True);z.SetLayerSet(k.LSET(k.LSET.AllCuMask()))
z.SetDoNotAllowZoneFills(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True)
po=z.Outline();po.NewOutline()
for x,y in [(72,35),(92,35),(92,50.1),(72,50.1)]:po.Append(mm(x),mm(y))
b.Add(z)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
title=k.TITLE_BLOCK();title.SetTitle('Robot V1 v0.4 - PROTO2');title.SetDate('2026-10-22');title.SetRevision('0.4-PROTO2');title.SetCompany('UIUC ECE445 - Team 55');b.SetTitleBlock(title)
k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
print('Imported routes, restored PTH masks, filled four ground layers')
