"""Derive connector positions and explicit provisional service volumes."""
from pathlib import Path
import json,csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
OUT=Path(__file__).parent
d=json.loads((OUT/'pcb_actual_interfaces.json').read_text());fps={x['ref']:x for x in d['footprints']}
# Front marked on actual PCB goes forward; component face remains upward.
# KiCad Y grows down, review X grows vehicle-left.
XOFFSET=8;YFRONT=16
def review(x,y):return 120+XOFFSET-x,y-50+YFRONT
def footprint_range(fp):
    lo=fp['bounds_mm']['min'];hi=fp['bounds_mm']['max']
    a=review(hi[0],lo[1]);b=review(lo[0],hi[1]);return [a[0],a[1],b[0],b[1]]
groups={'front':['J17','J18','J8'],'left':['J21','J14','J12','J9'],'right':['J15','J13','J10'],'rear':['J1','J2','J3'],'top':['J20','J22','J23','J24','JP1','JP2','JP3','JP4','SW1','SW2']}
records=[];volumes=[]
for side,refs in groups.items():
    for ref in refs:
        fp=fps[ref];xy=review(*fp['position_mm']);bb=footprint_range(fp)
        direction='upward insertion (+Z)' if 'Vertical' in fp['footprint'] else ('vehicle-left (+X)' if ref in ['J21','J9'] else 'vehicle-right (-X)' if ref=='J10' else 'rear (+Y)' if ref in ['J1','J2','J3'] else 'top finger/tool access')
        records.append({'reference':ref,'value':fp['value'],'board_zone':side,'PCB_xy_mm':fp['position_mm'],'review_pin1_xy_mm':xy,'rotation_deg':fp['rotation_deg'],'DNP':fp['DNP'],'mating_or_access_direction':direction,'footprint':fp['footprint'],'pins':[{'pin':p['number'],'net':p['net']}for p in fp['pads']]})
        if ref=='J21':
            # USB inserted from left through open side ahead of the relocated Tag.
            lo=[bb[2],xy[1]-7.5,19.6];hi=[135.4,xy[1]+7.5,31.6];purpose='USB insertion sweep to outside frame; 15 wide x12 high trial cable body'
        elif ref in ['J1','J2','J3']:
            lo=[bb[0]-1,bb[3],19.6];hi=[bb[2]+1,bb[3]+25,39.6];purpose='25 mm wire dressing depth; actual cable gauge/bend radius unmeasured'
        elif ref in ['J9','J10']:
            lo=[bb[0]-30 if ref=='J10'else bb[2],bb[1]-1,19.6];hi=[bb[0]if ref=='J10'else bb[2]+30,bb[3]+1,39.6];purpose='30 mm side wire dressing envelope'
        elif 'Vertical' in fp['footprint']:
            lo=[bb[0]-2,bb[1]-2,19.6];hi=[bb[2]+2,bb[3]+2,49.6];purpose='30 mm vertical plug/removal allowance; plug not yet measured'
        else:
            lo=[xy[0]-7,xy[1]-7,24];hi=[xy[0]+7,xy[1]+7,54];purpose='Finger/tool approach from open top'
        volumes.append({'name':'CLEAR_'+ref,'min_mm':lo,'max_mm':hi,'purpose':purpose,'status':'design allowance, not measured connector size','DNP':fp['DNP']})
    # Existing footprints specify tool access from above for horizontal terminals.
for ref in ['J1','J2','J3','J9','J10']:
    bb=footprint_range(fps[ref]);volumes.append({'name':'CLEAR_TOOL_'+ref,'min_mm':[bb[0]-2,bb[1]-2,29.6],'max_mm':[bb[2]+2,bb[3]+2,59.6],'purpose':'Screwdriver approach from above','status':'provisional access volume','DNP':False})
ant=[review(106,29.25),review(58,50.25)]
volumes.append({'name':'CLEAR_ESP32_ANTENNA','min_mm':[ant[0][0],ant[0][1],19.6],'max_mm':[ant[1][0],ant[1][1],60],'purpose':'Actual KiCad front antenna courtyard projected upward; keep power modules and harnesses away','status':'layout keepout, not RF certification','DNP':False})
(OUT/'pcb_connector_service.json').write_text(json.dumps({'mounting':'Front PCB edge y=50 toward vehicle front, component face up. Review X=128-PCB_X; Y=PCB_Y-34. Board bottom18/top19.6.','interfaces':records,'service_volumes':volumes,'missing_3d_models':[p['ref']for p in fps.values()if not p['DNP']and not p['models']and not p['ref'].startswith(('H','TP'))]},indent=2))
with (OUT/'pcb_connector_table.csv').open('w',newline='')as q:
    w=csv.writer(q);w.writerow(['Reference','Function','Board zone','KiCad X mm','KiCad Y mm','Review X mm','Review Y mm','Mating/access direction','DNP'])
    for r in records:w.writerow([r['reference'],r['value'],r['board_zone'],*r['PCB_xy_mm'],*r['review_pin1_xy_mm'],r['mating_or_access_direction'],r['DNP']])
fig,ax=plt.subplots(figsize=(13,11));ax.add_patch(Rectangle((50,50),140,120,facecolor='#eef4ef',edgecolor='#294b3c',lw=2))
for fp in fps.values():
    lo=fp['bounds_mm']['min'];hi=fp['bounds_mm']['max']
    color='#ec9e45' if fp['ref'].startswith('J') else '#75a18c' if fp['ref'].startswith('PS') else '#adb8c1'
    ax.add_patch(Rectangle(lo,hi[0]-lo[0],hi[1]-lo[1],facecolor=color,alpha=.18 if fp['DNP']else .45,edgecolor='#526071',lw=.35))
for r in records:
    x,y=r['PCB_xy_mm'];ref=r['reference']
    if r['board_zone']=='left':tx,ty=32,y
    elif r['board_zone']=='right':tx,ty=204,y
    elif r['board_zone']=='rear':tx,ty=x+(5 if ref=='J3'else 0),182
    elif r['board_zone']=='front':tx,ty=x+4,43
    else:tx,ty=x+5,y-3
    ax.annotate(ref+(' (DNP)' if r['DNP']else ''),(x,y),xytext=(tx,ty),fontsize=8.5,ha='center',arrowprops=dict(arrowstyle='-',color='#475569',lw=.6),bbox=dict(fc='white',ec='none',alpha=.8,pad=.8))
ax.text(82,34,'ESP32 ANTENNA\nKEEP CLEAR',ha='center',va='center',fontsize=10,color='#a33d28',weight='bold')
ax.set_xlim(22,220);ax.set_ylim(190,20);ax.set_aspect('equal');ax.set_xlabel('Actual KiCad X (mm)');ax.set_ylabel('Actual KiCad Y (mm)')
ax.set_title('v0.4 ACTUAL PCB INTERFACES | FRONT UP, COMPONENT FACE UP',fontsize=15,weight='bold',pad=20)
fig.text(.12,.035,'Horizontal terminals: side wire entry + top screwdriver access. Pin headers: vertical mating.\nMechanical placement: board bottom Z18; PCB shifted forward12 and vehicle-left8; side Tags moved rearward25.',fontsize=10)
fig.savefig(OUT/'pcb_connector_map.png',dpi=150,bbox_inches='tight')
print('Saved actual connector map, pin-net table and provisional service volumes.')
