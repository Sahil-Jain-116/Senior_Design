"""Prepare the front-PCB/rear-power revision without changing M02 deliverables."""
from pathlib import Path
import json
OLD=Path(__file__).parent;OUT=OLD.parent/'minimal_chassis_v3';OUT.mkdir(exist_ok=True)
for n in ['pcb_actual_interfaces.json','PCB_v04_actual_populated.step','PCB_actual_local_reference.stl','motor_poses.json','FIT0450_local_reference.stl','tag_layout.json']:
    (OUT/n).write_bytes((OLD/n).read_bytes())
for sub in ['stl_review_only','stl_print_oriented','reference_stl']:(OUT/sub).mkdir(exist_ok=True)
service=json.loads((OLD/'pcb_connector_service.json').read_text())
for r in service['interfaces']:
    r['review_pin1_xy_mm']=[r['review_pin1_xy_mm'][0]-8,r['review_pin1_xy_mm'][1]-92]
for r in service['service_volumes']:
    for k in ['min_mm','max_mm']:r[k]=[r[k][0]-8,r[k][1]-92,r[k][2]+30]
    if r['name']=='CLEAR_J21':r['max_mm'][0]=135.4
for side,lo,hi in [('right',[-59.91375,-34.4,9.6],[-29.91375,-14.8,27.7]),('left',[29.91375,-34.4,9.6],[59.91375,-14.8,27.7])]:
    service['service_volumes'].append({'name':'CLEAR_MOTOR_PLUG_'+side,'min_mm':lo,'max_mm':hi,'purpose':'30 mm inward insertion/dressing space from vendor connector face; both motor power and encoder sockets','status':'Vendor socket direction confirmed; cable envelope provisional, not measured','DNP':False})
service['mounting']='Component face up, FRONT edge toward vehicle front. Review X=120-PCB_X; Y=PCB_Y-126; board bottom48/top49.6.'
(OUT/'pcb_connector_service.json').write_text(json.dumps(service,indent=2))
# Reproducible fresh native recipe for the same revised geometry.
s=(OLD/'fusion_build_complete.py').read_text().replace('minimal_chassis_v2','minimal_chassis_v3').replace('M02','M03')
s=s.replace("('pcb_bottom',18,'Provisional populated underside clearance above caster bridge')","('pcb_bottom',48,'Raised main PCB; motor and harness clearance underneath')")
s=s.replace("3,190,'floor_t',5", "3,94,'floor_t',5")
start=s.index('        # PCB seats are broad bearing surfaces; locator pins only locate.')
end=s.index('        for label,x,y,w,h in',start)
s=s[:start]+'''        # Front columns stand forward of motor tongues; short caps reach PCB holes.
        for x in [-66,66]:
            for y in [-72,40]:
                if y<0:
                    rect(base,'PCB corner seat',x-4,-84,8,8,'floor_t','pcb_bottom-4 mm-floor_t')
                    rect(base,'PCB short offset bearing cap',x-4,-84,8,16,'pcb_bottom-4 mm',4)
                else:rect(base,'PCB corner seat',x-4,y-4,8,8,'floor_t','pcb_bottom-floor_t')
                peg(base,'PCB locator - D3.2 board hole',x,y,'pcb_bottom',2.8,1.4)
                tx=x-11 if x>0 else x+11
                rect(base,'PCB edge tie slot',tx-2,y-9,4,3,0,'floor_t','cut')
'''+s[end:]
s=s.replace("('Battery',-53,-72,43,84),('Converter',16,-81,39,70)","('Battery',-84,64,43,84),('Converter',38,64,39,70)")
# Image exports are omitted: an earlier Fusion session displayed a blank canvas.
s='\n'.join(line for line in s.splitlines() if 'saveAsImageFile(' not in line)+'\n'
(OUT/'fusion_build_complete.py').write_text(s)
compile(s,'M03 recipe','exec')
print('M03 preparation complete; no Fusion or printer commands executed.')
