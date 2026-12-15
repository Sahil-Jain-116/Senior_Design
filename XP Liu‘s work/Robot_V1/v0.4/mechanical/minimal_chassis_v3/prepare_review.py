"""Create M03 review drawings from the documented placements, without slicing."""
from pathlib import Path
OUT=Path(__file__).parent;OLD=OUT.parent/'minimal_chassis_v2'
s=(OLD/'make_layout.py').read_text().replace('M02 CLEAN','M03 FRONT PCB / REAR POWER')
s=s.replace("-62,16,140,120,'PCB 140 x 120\\nBottom Z18", "-70,-76,140,120,'PCB 140 x 120\\nBottom Z48")
s=s.replace('for x in [-58,74]:','for x in [-66,66]:').replace('for y in [20,132]:','for y in [-72,40]:')
s=s.replace("-53,-72,43,84", "-84,64,43,84").replace('16,-81,39,70','38,64,39,70')
s=s.replace('79.205,31.5,56.195,15','71.205,-60.5,64.195,15').replace('22,-4.75,48,21','14,-96.75,48,21')
s=s.replace('[(56.845,13.22),(41.845,13.22),(16.695,23.37)]','[(48.845,13.22),(33.845,13.22),(8.695,23.37)]').replace('x,133.125,w,25','x,41.125,w,25')
s=s.replace("ax.add_patch(Circle((0,135),10", "for x in [-59.91375,29.91375]:rect(ax,x,-34.4,30,19.6,'Motor\\nplug','#fca5a5',.7)\nax.add_patch(Circle((0,135),10")
s=s.replace("'Caster\\nunder PCB'","'Caster'")
s=s.replace("rect(side,-72,H+3,84,71", "rect(side,64,H+3,84,71")
s=s.replace('rect(side,16,H+18,120,1.6','rect(side,-76,H+48,120,1.6').replace('rect(side,16,H+19.6,120,30','rect(side,-76,H+49.6,120,30')
s=s.replace("'PCB bottom Z18\\nCaster roof top Z13.15',xy=(121,31.85),xytext=(20,63)","'PCB bottom Z48\\nMotor maximum Z33.635',xy=(-10,H+48),xytext=(-60,123)")
s=s.replace('final PCB / connector layout','front PCB / rear power / motor plug access')
s=s.replace('Confirmed hardware sizes and unknown fit dimensions','Motor plug blocks reserve30 mm inward of vendor sockets. Confirmed sizes and unknown fit dimensions')
(OUT/'make_layout.py').write_text(s)
# This script re-derives the actual PCB connector locations in the revised datum.
s=(OLD/'pcb_service_review.py').read_text().replace('XOFFSET=8;YFRONT=16','XOFFSET=0;YFRONT=-76')
s=s.replace('19.6','49.6').replace('31.6','61.6').replace('39.6','69.6').replace('49.6];purpose=\'30 mm vertical','79.6];purpose=\'30 mm vertical')
s=s.replace('29.6','59.6').replace('59.6],\'purpose\':\'Screwdriver','89.6],\'purpose\':\'Screwdriver')
s=s.replace('xy[1]-7,24','xy[1]-7,54').replace('xy[1]+7,54','xy[1]+7,84')
s=s.replace('ant[1][1],60','ant[1][1],90')
s=s.replace('Review X=128-PCB_X; Y=PCB_Y-34. Board bottom18/top19.6.','Review X=120-PCB_X; Y=PCB_Y-126. Board bottom48/top49.6.')
s=s.replace('board bottom Z18; PCB shifted forward12 and vehicle-left8; side Tags moved rearward25.','board bottom Z48; front PCB above motors; rear power; motor plugs have inward30 mm reserves.')
# Preserve the reviewed service-volume JSON including motor socket corridors.
start=s.index("(OUT/'pcb_connector_service.json').write_text")
end=s.index("\nwith (OUT/'pcb_connector_table.csv')",start)
s=s[:start]+s[end:]
(OUT/'pcb_service_review.py').write_text(s)
for n in ['make_layout.py','pcb_service_review.py']:compile((OUT/n).read_text(),n,'exec')
print('M03 dimensioned drawing and connector table scripts ready.')
