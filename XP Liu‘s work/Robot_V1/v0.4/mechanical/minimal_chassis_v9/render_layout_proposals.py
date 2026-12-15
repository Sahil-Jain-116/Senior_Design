"""Dimensioned packaging study; these compact outlines are not print geometry."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon,Circle
P=Path(__file__).parent
fig,axes=plt.subplots(1,2,figsize=(15,10),facecolor='#f6f8fb')
def dim(ax,a,b,text,offset=0):
    ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='<->',color='#263d50',lw=1))
    ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+offset,text,ha='center',va='center',fontsize=10,color='#263d50',bbox=dict(facecolor='#f6f8fb',edgecolor='none',pad=1))
def rect(ax,x,y,w,h,color,label=None,alpha=.65,hatch=None):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=color,alpha=alpha,edgecolor='#4b606e',lw=1,hatch=hatch))
    if label:ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=9,color='#173044')

for ax,option,shift,width in [(axes[0],'A',25,232),(axes[1],'B',45,224)]:
    ax.set_facecolor('#f6f8fb');left=127-width/2;right=127+width/2;front=5+shift
    ax.add_patch(Rectangle((11,5),232,300,fill=False,ls='--',edgecolor='#9aa7af',lw=1.5))
    outline=[(47,front),(207,front),(right,90),(right,305),(left,305),(left,90)]
    ax.add_patch(Polygon(outline,closed=True,facecolor='#dbe9ef',edgecolor='#237d82',lw=2))
    for x in [28.5,200.5]:rect(ax,x,91.5,25,65,'#6e7780','65 mm\nwheel',.85)
    for x in [54.5,174.5]:
        rect(ax,x,110.8,25,41.7,'#e6b062','Motor',.9)
        for y in [117,142]:rect(ax,x,y-2.1,25,4.2,'#805324',None,.7)
    rect(ax,57,159,140,120,'#71a58b',None,.32)
    ax.text(127,174,'PCB 140 x 120 / Z52 retained',ha='center',fontsize=9,color='#173044')
    rect(ax,88.8,186,79.2,48,'#caa983','Converter\nbelow PCB',.8)
    ax.add_patch(Circle((127,260),8,facecolor='#748698',edgecolor='white'))
    ax.text(127,277,'Caster / H20',ha='center',fontsize=9)
    if option=='A':
        rect(ax,98.2,61.7,57.6,92.6,'#aa8cae','Battery\nframe\n57.6 x 92.6',.7)
        body=(105.5,66.5,43,83.6)
    else:
        rect(ax,80.7,79.2,92.6,57.6,'#aa8cae','Battery frame rotated 90 deg\n92.6 x 57.6',.7)
        body=(85.2,86.5,83.6,43)
    ax.add_patch(Rectangle(body[:2],body[2],body[3],fill=False,edgecolor='#603e67',lw=1.2))
    for x,w,label in [(81.5,25.4,'ToF'),(113.5,27,'CAM'),(147.1,25.4,'ToF')]:
        rect(ax,x,10.25+shift,w,1.5,'#cc8d63',None,1)
        ax.text(x+w/2,5+shift-4,label,ha='center',va='bottom',fontsize=8)
        rect(ax,x,12.5+shift,w,20,'#dfb77c',None,.4,'//')
    for x in [25,209]:rect(ax,x,249,20,36,'#5d999b','UWB',.75)
    for x in [left+3,right-6.2]:rect(ax,x,210.75,3.2,68.5,'#4b677c',None,.9)
    for x in [32.75,152.75]:rect(ax,x,297.8,68.5,3.2,'#4b677c',None,.9)
    ax.text(127,318,'Two side + two rear small Tags retained',ha='center',fontsize=9,color='#425b6e')
    dim(ax,(left,330),(right,330),str(width)+' mm')
    dim(ax,(260,front),(260,305),str(300-shift)+' mm')
    dim(ax,(47,front-12),(207,front-12),'160 mm nose')
    ax.text(127,-24,('A | keep battery direction' if option=='A' else 'B | rotate battery frame in plan'),ha='center',fontsize=16,fontweight='bold',color='#21384c')
    ax.text(127,-12,('25 mm shorter; width retained' if option=='A' else '45 mm shorter; target 8 mm narrower'),ha='center',fontsize=11,color='#52697b')
    ax.set_xlim(-2,284);ax.set_ylim(345,-38);ax.set_aspect('equal');ax.axis('off')
fig.suptitle('M09 / next compact chassis — packaging proposals',fontsize=23,fontweight='bold',color='#21384c',y=.98)
fig.text(.07,.055,'Dashed outline: M08 232 x 300 mm. Hatched blocks: retained 20 mm sensor-header reserves.',fontsize=11,color='#52697b')
fig.text(.07,.03,'B requires new battery locating/pin/tie positions and jointly rebuilt shell/base edges. Neither outline is a print file.',fontsize=11,color='#52697b')
plt.subplots_adjust(left=.03,right=.97,top=.92,bottom=.09,wspace=.08)
fig.savefig(P/'compact_layout_options.png',dpi=160)
fig.savefig(P/'compact_layout_options.svg')
report={'status':'Packaging proposals, not implemented print geometry',
 'baseline_mm':[232,300],
 'A':{'bounds_mm':[232,275],'front_shift_mm':25,'nose_width_mm':160,'battery_rotation_deg':0,'sensor_reserve_to_battery_body_mm':9.0},
 'B':{'target_bounds_mm':[224,255],'front_shift_mm':45,'nose_width_mm':160,'battery_rotation_deg':90,
      'battery_frame_bounds_xy_mm':[80.7,79.2,173.3,136.8],
      'battery_body_bounds_xy_mm':[85.2,86.5,168.8,129.5],
      'sensor_reserve_to_battery_body_mm':9.0,'battery_frame_to_motor_saddle_gap_mm':1.2,
      'battery_body_to_old_antenna_reserve_y_gap_mm':8.75,
      'bounding_area_reduction_percent':round((1-224*255/(232*300))*100,1),
      'retained_wheel_outer_width_mm':197,'side_tag_shift_inward_mm':4,
      'provisional_min_side_tag_rail_to_UWB_support_mm':1.4,
      'required_checks':['Battery zip-tie head and motor tie insertion access','Complete shell/Tag/UWB joint geometry','Physical connector bends','Update Tag extrinsics if side carriers move']}}
(P/'compact_layout_options.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
