from pathlib import Path
OUT=Path(__file__).parent;OLD=OUT.parent/'minimal_chassis_v2'
s=(OLD/'fusion_complete_references.py').read_text().replace('minimal_chassis_v2','minimal_chassis_v3').replace('M02','M03').replace('ECE445_M03_complete_chassis','ECE445_M03_front_PCB_rear_power')
s=s.replace("-62,16,140,120,18,1.6", "-70,-76,140,120,48,1.6")
s=s.replace('for x in [-58,74]:','for x in [-66,66]:').replace('for y in [20,132]:drill_z(co,x,y,18,3.2,1.6)','for y in [-72,40]:drill_z(co,x,y,48,3.2,1.6)')
s=s.replace('-53,-72,43,84,3,71','-84,64,43,84,3,71').replace('16,-81,39,70,3,32','38,64,39,70,3,32')
(OUT/'fusion_complete_references.py').write_text(s)
s=(OLD/'fusion_pcb_service_volumes.py').read_text().replace('minimal_chassis_v2','minimal_chassis_v3').replace('M02','M03').replace('ECE445_M03_complete_chassis','ECE445_M03_front_PCB_rear_power')
s=s.replace('13.5,0,-1,0,16.1,0,0,1,(18-lo[2])/10','12.7,0,-1,0,6.9,0,0,1,(48-lo[2])/10').replace("'board_bottom_target_mm':18","'board_bottom_target_mm':48")
(OUT/'fusion_pcb_service_volumes.py').write_text(s)
p=OUT/'fusion_build_complete.py';s=p.read_text().replace('ECE445_M03_complete_chassis','ECE445_M03_front_PCB_rear_power').replace('ECE445 M03 - clean chassis with replaceable interfaces','ECE445 M03 FINAL - front PCB above motors - rear power');p.write_text(s)
for n in ['fusion_build_complete.py','fusion_complete_references.py','fusion_pcb_service_volumes.py']:compile((OUT/n).read_text(),n,'exec')
print('Fresh M03 recipe and reference scripts checked.')
