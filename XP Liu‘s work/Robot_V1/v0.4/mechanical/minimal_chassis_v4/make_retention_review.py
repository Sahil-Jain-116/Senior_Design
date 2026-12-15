"""Dimensioned retention diagrams, using final construction coordinates."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon
P=Path(__file__).parent
fig,axs=plt.subplots(2,2,figsize=(15,12),facecolor='#f7f9fc')
def box(a,x,y,w,h,c,alpha=1):a.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor='#263548',lw=1,alpha=alpha))
def note(a,t,xy,pt):a.annotate(t,xy,xytext=pt,fontsize=9,arrowprops={'arrowstyle':'->','color':'#263548'})
a=axs[0,0]
box(a,-17,0,34,3,'#98a9bd');box(a,-12,3,24,4.3,'#b3c7de')
box(a,-9.3,7.3,18.6,22.5,'#f5cc62')
for x in [-12,9.6]:box(a,x,7.3,2.4,6,'#b3c7de')
box(a,-12.5,30.1,25,3,'#f59e62')
for x in [-12.5,11]:box(a,x,8.8,1.5,21.3,'#f59e62')
for sign in [-1,1]:
    a.add_patch(Polygon([(sign*11,8.8),(sign*10,9.8),(sign*10,11),(sign*11,11)],fc='#f59e62',ec='#263548'))
    box(a,sign*10.2-0.7,8.5,1.4,2.7,'white',.7)
note(a,'Printed cover: 25 x 36 x 3\nPrint roof-down',(-3,32),(17,39))
note(a,'1.5 mm latch arms\nFlex outward to release',(12,18),(17,25))
note(a,'Hook engages BASE post window\nNo motor ties',(10.5,10),(17,7))
note(a,'Gearbox: 18.6 mm\nSide clearance: 0.3 mm',(0,18),(-44,29))
note(a,'Base posts anchor the cover\nDirect floor bearing',(0,4),(-44,9))
a.set(xlim=(-46,46),ylim=(-4,48),aspect='equal',title='A | MOTOR CAP + BASE LATCH POSTS (section at Y=-61)')
a=axs[0,1]
box(a,-12,0,24,3,'#98a9bd');box(a,-4,3,8,49,'#b3c7de');box(a,-1.8,0,3.6,52,'white')
box(a,-8,52,16,1.6,'#9cd5b4');box(a,-1.6,52,3.2,1.6,'white')
a.plot([0,0,10,10,8],[55,-.8,-.8,54.5,54.5],color='#c54a47',lw=3)
note(a,'PCB bottom Z52\nExisting D3.2 mounting hole',(0,53),(-37,62))
note(a,'Straight 8 x 8 column\nVertical D3.6 tie passage',(3,31),(15,38))
note(a,'Soft washer under tie head\n2.5 mm tie; gently tightened',(0,55),(15,63))
note(a,'Return slot outside PCB edge\nNo offset cap / overhang',(10,5),(15,14))
a.set(xlim=(-40,51),ylim=(-4,76),aspect='equal',title='B | FOUR STRAIGHT PCB SUPPORTS')
a=axs[1,0]
box(a,-123,0,40,3,'#98a9bd');box(a,-119,3,29,15,'#b3c7de');box(a,-96,18,4,35,'#b3c7de');box(a,-116,18,3,6,'#b3c7de')
box(a,-112,18,12,75,'#a8c2ef')
a.plot([-116.5,-116.5,-112.5,-112.5,-99.5,-99.5,-92.5,-92.5,-116.5],[-.8,24,30,94,94,54,53,-.8,-.8],color='#c54a47',lw=3)
note(a,'Soft band over phone\nKeep clear of lenses/buttons',(-105,94),(-138,109))
note(a,'Front/rear slots align\nthrough shoe and deck',(-116.5,4),(-145,45))
note(a,'Width-adjustable shoe\nSupports the phone weight',(-100,10),(-87,45))
a.set(xlim=(-147,-70),ylim=(-5,122),aspect='equal',title='C | PHONE RETENTION (schematic band path)')
a=axs[1,1]
box(a,121,0,14.4,3,'#98a9bd');box(a,128,3,7.4,1.25,'#f59e62')
box(a,129.8,5,3.2,14,'#b9c1d0');
box(a,133.3,0,1.4,4.25,'white')
a.plot([134,134,136.2,136.2,134],[-.8,4.9,4.9,-.8,-.8],color='#c54a47',lw=2.5)
note(a,'Existing Tag carrier\n3.2 thick; slide fit unchanged',(131,16),(115,26))
note(a,'Rear support has no peg\nFront pair locates the frame',(131,3.2),(112,10))
note(a,'Tie outside Tag face\nHead below / outside frame',(136,2),(140,12))
note(a,'Flat chassis ear bears frame\n18.6 mm underside bridge along Y',(126,2),(118,-10))
a.set(xlim=(110,158),ylim=(-14,34),aspect='equal',title='D | LIFT-OFF FRAME: BEARING + LOCATOR + TIE')
for a in axs.flat:a.grid(alpha=.15);a.set_xlabel('mm');a.set_ylabel('Z (mm)')
fig.suptitle('M04 | HOW THE PARTS ARE FIXED',fontsize=19,weight='bold',x=.05,ha='left')
fig.text(.05,.025,'Orange: removable printed part. Blue/gray: chassis or seat. Red: soft strap (PCB/phone/frame only).\nMotor cover flex and printed clearances require a fit coupon. Diagram paths are assembly guides, not load or material certification.',fontsize=10)
fig.tight_layout(rect=(.02,.07,.99,.94));fig.savefig(P/'retention_review.png',dpi=155);fig.savefig(P/'retention_review.svg')
