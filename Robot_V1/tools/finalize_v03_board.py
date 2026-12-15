"""Set explicit draft metadata and serialize the reviewed native board."""
from pathlib import Path
import pcbnew as k
p=Path(__file__).resolve().parents[1]/'v0.3/Robot_V1.kicad_pcb'
b=k.LoadBoard(str(p));title=k.TITLE_BLOCK()
title.SetTitle('Robot V1 v0.3 - DRAFT');title.SetDate('2026-10-08')
title.SetRevision('0.3-DRAFT');title.SetCompany('UIUC ECE445 - Team 55')
title.SetComment(0,'DRAFT - DO NOT FABRICATE; see PCB_Review_Report.txt')
b.SetTitleBlock(title);k.SaveBoard(str(p),b)
print('Native board saved with explicit DRAFT title block')
