"""Resume export after unsupported root display-name assignment; geometry is built."""
from pathlib import Path
import json
import adsk.core as c
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b')
c.Application.get().activeDocument.name='ECE445 M07B - centered PCB snap clips - horizontal phone straps'
exec(compile((P/'fusion_export_final.py').read_text(),'final_clean_export','exec'))
(P/'rebuild_finished.txt').write_text('Final base with snap clips exported and reopened. Inspect native report.')
with (P/'rebuild_progress.txt').open('a') as q:q.write('Final clean base exported and reopened\n')
