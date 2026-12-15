"""Apply the documented v0.4 manufacturing rules without DRC exclusions."""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

import json
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'v0.4/Robot_V1.kicad_pro'
j=json.loads(p.read_text())
j['board']['design_settings']['rules'].update(min_clearance=.16,min_track_width=.16,min_through_hole_diameter=.3,min_via_diameter=.6,min_hole_clearance=.16,min_copper_edge_clearance=.5)
j['board']['design_settings']['drc_exclusions']=[]
p.write_text(json.dumps(j,indent=2)+'\n')
nets=['USB_CC1','USB_CC2','USB_VBUS','USB_DM_PORT','USB_DP_PORT']
condition=' || '.join(f"{item}.NetName == '{n}'" for item in ['A','B'] for n in nets)
p.with_suffix('.kicad_dru').write_text(f'(version 1)\n(rule "USB local clearance" (condition "{condition}") (constraint clearance (min 0.16mm)))\n')
