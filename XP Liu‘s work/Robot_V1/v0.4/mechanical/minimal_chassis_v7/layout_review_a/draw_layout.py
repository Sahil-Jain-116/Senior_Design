"""Dimensioned 2D packaging proposal only; no Fusion or printer operations."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, FancyArrowPatch

P=Path(__file__).parent
C={'ink':'#203746','muted':'#637681','pcb':'#d9ebf6','motor':'#edb779','power':'#d8e8ce','phone':'#d7d0e9','tag':'#9584ac','wire':'#bb6241','pale':'#f5f7f8'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none'})

def rect(ax,x,y,w,h,fc='none',ec=None,lw=1.2,ls='-',z=2,alpha=1):
    p=Rectangle((x,y),w,h,facecolor=fc,edgecolor=ec or C['ink'],linewidth=lw,linestyle=ls,zorder=z,alpha=alpha)
    ax.add_patch(p);return p
def label(ax,x,y,s,size=10,col=None,**kw):
    return ax.text(x,y,s,ha='center',va='center',fontsize=size,color=col or C['ink'],zorder=25,**kw)
def arrow(ax,a,b,col=None,style='->',lw=1.5,ls='-',z=10):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle=style,mutation_scale=11,linewidth=lw,color=col or C['ink'],linestyle=ls,zorder=z))
def dimh(ax,x1,x2,y,txt):
    arrow(ax,(x1,y),(x2,y),style='<->',lw=.8)
    for x in [x1,x2]:ax.plot([x,x],[y-2,y+3],color=C['muted'],lw=.8)
    label(ax,(x1+x2)/2,y-4,txt,10,bbox={'facecolor':'white','edgecolor':'none','pad':1})
def dimv(ax,y1,y2,x,txt):
    arrow(ax,(x,y1),(x,y2),style='<->',lw=.8)
    for y in [y1,y2]:ax.plot([x-3,x+3],[y,y],color=C['muted'],lw=.8)
    label(ax,x-5,(y1+y2)/2,txt,10,rotation=90,bbox={'facecolor':'white','edgecolor':'none','pad':1})
def badge(ax,x,y,n):
    ax.add_patch(Circle((x,y),4.5,color=C['ink'],zorder=20));label(ax,x,y,str(n),10,'white')

fig=plt.figure(figsize=(14,12.5),facecolor='white')
ax=fig.add_axes([.06,.075,.60,.83]);ax.set_aspect('equal');ax.set_xlim(-151,144);ax.set_ylim(318,-30);ax.axis('off')
fig.text(.065,.965,'M07  /  LAYOUT REVIEW A',fontsize=22,weight='bold',color=C['ink'])
fig.text(.065,.938,'2D packaging proposal only  |  millimetres  |  front at top  |  approval before 3D CAD',fontsize=11,color=C['muted'])

# Display coordinates: horizontal = -legacy X; longitudinal = legacy Y + 140.
rect(ax,-116,0,232,300,C['pale'],lw=2)
rect(ax,-112,3,224,294,'white',ec='#aebac2',lw=1)
label(ax,0,-25,'FRONT / direction of travel',11,weight='bold')
arrow(ax,(0,-4),(0,-17))
dimh(ax,-116,116,-13,'232 overall target')
dimv(ax,0,300,-137,'300 overall target')
label(ax,-116,-4,'L',11,weight='bold');label(ax,116,-4,'R',11,weight='bold')

# Main board remains in the M06 orientation.
rect(ax,-70,89,140,120,C['pcb'],ec='#477b99',lw=2,z=3)
label(ax,0,117,'MAIN PCB',13,weight='bold')
label(ax,0,127,'140 x 120  |  bottom Z = 52',10)
label(ax,0,136,'Original orientation retained',9)
for x in [-66,66]:
    for y in [93,205]:
        rect(ax,x-4,y-4,8,8,'white',ec='#477b99',z=6)
        ax.add_patch(Circle((x,y),1.6,fill=False,edgecolor='#477b99',zorder=7))
dimh(ax,-66,66,215,'132 post pitch')
label(ax,0,221,'112 front/rear post pitch',9)
badge(ax,54,99,1)

# Keep-outs are design/service allowances, not measured plug envelopes.
rect(ax,-62,68.25,48,21,'#f5dfcf',ec=C['wire'],ls='--',z=4)
label(ax,-38,80,'ANTENNA\nkeep-out',8)
for x,w in [(-62.065,13.22),(-47.065,13.22),(-32.065,23.37)]:
    rect(ax,x,206.125,w,25,'none',ec=C['wire'],ls='--',lw=1,z=6)
label(ax,-39,237,'Rear power plugs',8,C['wire'])
arrow(ax,(-71.2,112),(-132,112),col='#477b99');label(ax,-107,105,'USB-C',9)
for x,s in [(-70,-1),(70,1)]:
    arrow(ax,(x,171),(s*101,171),col=C['wire'])
label(ax,-88,180,'J9',8,C['wire']);label(ax,87,180,'J10',8,C['wire'])

# Wheel and motor placement: source vendor model + proposed translation.
for s in [-1,1]:
    rect(ax,s*86-12.5,86.5,25,65,'#d1d7dc',ec='#53616b',z=4)
    label(ax,s*86,119,'D65\nx25',10)
    mx=33.91375 if s>0 else -78.3
    rect(ax,mx,102.8,44.38625,75.48212,C['motor'],ec='#a36129',ls='--',z=5,alpha=.48)
    label(ax,s*54,151,'FIT0450\nunder PCB',9)
    px=3.91375 if s>0 else -33.91375
    rect(ax,px,157.6,30,19.6,'none',ec=C['wire'],ls='--',z=7)
    arrow(ax,(s*34,167),(s*6,167),col=C['wire'])
ax.plot([-100,100],[119,119],ls=':',color='#53616b',lw=1,zorder=7)
label(ax,0,185,'30 mm inward motor plug access',8,C['wire'])
badge(ax,0,152,2)

# Adjustable landscape phone; exact phone remains provisional.
rect(ax,-82.5,45,165,12,C['phone'],ec='#706389',z=5)
for x in [-86,58]:rect(ax,x,38,28,29,'none',ec='#706389',ls='--',z=4)
label(ax,0,51,'PHONE  /  landscape',10)
label(ax,0,63,'165 x 75 x 12 example; adjustable shoes',8)
badge(ax,98,51,3)

# Front sensors project ahead of the recessed front Tag plane.
for x in [-32.8,32.8]:
    rect(ax,x-12.7,5,25.4,2,'#93b9af',z=6)
    rect(ax,x-11.5,7.5,23,20,'none',ec='#61958a',ls='--',z=4)
    label(ax,x,15,'ToF',8)
    arrow(ax,(x,4),(x,-2),col='#61958a')
rect(ax,-13.5,5,27,2,'#93b9af',z=6)
rect(ax,-12.8,7.5,25.6,20,'none',ec='#61958a',ls='--',z=4)
label(ax,0,15,'CAM',8);arrow(ax,(0,4),(0,-2),col='#61958a')
label(ax,0,24,'20 mm rear plug reserve',8,'#426b63')
badge(ax,53,12,4)

# All-small Tag carrier geometry is preserved, not scaled.
for x in [-75,75]:
    rect(ax,x-39.55,29.5,79.1,8.2,'none',ec=C['tag'],lw=1.2,z=7)
    rect(ax,x-34.25,32,68.5,3.2,'#dcd5e7',ec=C['tag'],z=8)
    label(ax,x,26,'small Tag',8,C['tag'])
for x in [-113,109.8]:
    rect(ax,x,205.75,3.2,68.5,'#dcd5e7',ec=C['tag'],z=8)
for x in [-60,60]:rect(ax,x-34.25,292.8,68.5,3.2,'#dcd5e7',ec=C['tag'],z=8)
badge(ax,105,282,7)

# UWB sockets are behind lateral motor terminal service areas; antennas stay high.
for x in [-92,92]:
    rect(ax,x-10,187,20,16,'#d2e8e1',ec='#447c6a',z=6)
    rect(ax,x-16,194.2,32,1.6,'#79a995',ec='#447c6a',z=7)
    label(ax,x,201,'UWB',8)

# Caster remains replaceable until actual flange and height are checked.
rect(ax,-32,181,64,46,'none',ec='#557466',ls='--',z=5)
ax.add_patch(Circle((0,204),12,fc='#e0e8e1',ec='#557466',lw=1.5,zorder=6))
label(ax,0,204,'CASTER',8)
badge(ax,44,223,6)

# Rear transverse power uses actual V2 trial-part outer dimensions.
rect(ax,10.4,230.2,92.6,57.6,C['power'],ec='#577443',lw=1.5,z=6)
rect(ax,14.7,237.5,84,43,'none',ec='#577443',lw=1,z=7)
label(ax,56.7,252,'BATTERY',11,weight='bold')
label(ax,56.7,262,'plate 84 x 43',9)
label(ax,56.7,272,'V2 frame 92.6 x 57.6',8)
for x in [33.7,79.7]:
    ax.plot([x,x],[231,287],color='#577443',lw=2.5,ls=':',zorder=9)
rect(ax,10.4,251,4.3,16,'white',ec=C['wire'],z=9)
arrow(ax,(10,259),(0,259),col=C['wire']);arrow(ax,(0,259),(0,230),col=C['wire'])
rect(ax,-103,235,79,48,C['power'],ec='#577443',lw=1.5,z=6)
rect(ax,-95.5,239.5,70,39,'none',ec='#577443',z=7)
label(ax,-63.5,251,'CONVERTER',10,weight='bold')
label(ax,-63.5,261,'70 x 39',9)
label(ax,-63.5,271,'V2 frame 79 x 48',8)
label(ax,-108,256,'latch',7,C['wire'],rotation=90)
dimh(ax,-24,10.4,245,'34.4')
rect(ax,-19.3,283,27,2,'#93b9af',z=10)
rect(ax,-18.6,261,25.6,20,'none',ec='#61958a',ls='--',z=7)
label(ax,-5.8,290,'rear CAM',7)
badge(ax,57,234,5)
label(ax,0,309,'REAR',11,weight='bold')

notes=[
 ('01  PCB stays facing forward','Four straight posts, 132 x 112 pitch.\nUSB-C remains on vehicle-left.\nPower connectors exit rearward.'),
 ('02  Motors below the PCB','Wheel centres: 172 nominal spacing.\nAxle 119 from nose; Z = 18.65.\n18.4 nominal motor-to-board gap.\nMotor wiring opens toward the centre.'),
 ('03  Phone remains adjustable','Tall backs: 65 above phone seat.\nTwo elastic bands retain the phone.\nCheck camera position for each phone;\nfront Tags must not cover its lens.'),
 ('04  Sensors ahead of front Tags','Left ToF / ESP32-CAM / right ToF.\nRear plugs have 20 reserved depth.\nFront Tag plane is 27 behind sensors.\nNo assumed ESP32-CAM-MB bracket.'),
 ('05  Two removable power mounts','Both long sides run left/right.\nBattery: two ties through the deck.\nConverter: short-end latch.\nOuter locators + pins; full battery rim.'),
 ('06  Caster and UWB','Caster centre 204 from nose;\nnominal saddle 64 x 46 under PCB.\nCheck loaded centre of gravity.\nTwo elevated UWB carriers, same pose.'),
 ('07  One removable Tag shell','All six carriers: original small 68.5.\nRail fit and lip profile stay unchanged.\nShell carries its own Tag uprights.\nFour bearing seats + filament cross-pins.')]
for i,(title,body) in enumerate(notes):
    yy=.893-i*.112
    fig.text(.69,yy,title,fontsize=12,weight='bold',color=C['ink'])
    fig.text(.69,yy-.019,body,fontsize=10.2,linespacing=1.48,va='top',color=C['muted'])
fig.text(.065,.032,'Dashed regions = hidden hardware / provisional service space. Shell outline and all placements are proposals, not released CAD.',fontsize=10,color=C['muted'])
fig.savefig(P/'layout_top.png',dpi=160)
fig.savefig(P/'layout_top.svg')
plt.close(fig)

# Side view is a superposition of layers, not a cut through every component.
fig=plt.figure(figsize=(14,6.6),facecolor='white')
ax=fig.add_axes([.07,.20,.88,.65]);ax.set_aspect('equal');ax.set_xlim(-15,314);ax.set_ylim(-25,160);ax.axis('off')
fig.text(.065,.94,'SIDE VIEW  /  HEIGHTS AND ACCESS',fontsize=20,weight='bold',color=C['ink'])
fig.text(.065,.892,'Front at left. Z = 0 at deck underside. Overlaid envelopes; dimensions marked provisional require physical confirmation.',fontsize=10.5,color=C['muted'])
ax.plot([-5,300],[-13.85,-13.85],color=C['muted'],lw=1.5);label(ax,280,-20,'nominal ground',9)
rect(ax,0,0,300,3,C['ink'])
ax.add_patch(Circle((119,18.65),32.5,fc='#e0e4e7',ec='#53616b',zorder=1))
label(ax,119,18.65,'D65',10)
rect(ax,102.8,3.7,75.48,29.9,C['motor'],ls='--',z=2,alpha=.6)
rect(ax,89,52,120,1.6,C['pcb'],ec='#477b99',z=4)
for y in [93,205]:rect(ax,y-4,3,8,49,'none',ec='#477b99',z=3)
label(ax,149,62,'PCB bottom Z52',11)
arrow(ax,(169,33.6),(169,52),style='<->',lw=1)
label(ax,190,43,'18.4 gap',9)
rect(ax,45,18,12,75,C['phone'],ec='#706389',z=4)
rect(ax,61,18,4,65,'none',ec='#706389',ls='--',z=3)
label(ax,51,104,'Phone example\n165 x 75 x 12',10)
rect(ax,5,12,2,40.5,'#93b9af',z=3)
rect(ax,7.5,14.5,20,40.5,'none',ec='#61958a',ls='--',z=2)
label(ax,14,65,'front CAM / ToF',9)
rect(ax,32,1.75,3.2,68.5,'#dcd5e7',ec=C['tag'],z=2)
rect(ax,292.8,1.75,3.2,68.5,'#dcd5e7',ec=C['tag'],z=2)
rect(ax,230.2,3,57.6,2.4,'#c7d7b8',z=3)
rect(ax,237.5,5.4,43,71,C['power'],ec='#577443',z=3,alpha=.85)
label(ax,259,88,'Battery + plate\n71 high (prior measured)',10)
rect(ax,239.5,5.4,39,32,'none',ec='#577443',ls='--',z=5)
label(ax,259,22,'converter\n32 nominal',8)
rect(ax,181,10.15,39,3,'none',ec='#557466',ls='--',z=3)
ax.add_patch(Circle((204,-1.85),12,fill=False,ec='#557466',ls='--',zorder=3))
label(ax,210,-20,'caster contact',9)
rect(ax,194.2,90,1.6,50.5,'#79a995',ec='#447c6a',z=5)
label(ax,208,130,'UWB\nantenna exposed',10)
arrow(ax,(150,96),(150,132),col=C['tag']);label(ax,139,144,'Shell lifts vertically',10,C['tag'])
label(ax,149,82,'Top plug access stays open',10,'#477b99')
arrow(ax,(93,-8),(205,-8),style='<->',lw=1);label(ax,149,-4,'112 post pitch',9)
fig.text(.065,.10,'Stance: wheel contacts at longitudinal 119; caster at 204 (85 wheel-to-caster). Actual hub offset and caster height are not yet verified.',fontsize=10,color=C['muted'])
fig.text(.065,.055,'PCB population, cable bends, converter terminals and phone lens clearance need the next 3D/physical check. No full-chassis 3D changes made.',fontsize=10,color=C['muted'])
fig.savefig(P/'layout_side.png',dpi=160);fig.savefig(P/'layout_side.svg');plt.close(fig)

data={'status':'AWAITING USER LAYOUT APPROVAL; 2D ONLY','units':'mm','display_coordinates':'x positive vehicle-right; y from front toward rear; z above deck underside','overall_target':[232,300],'deck_main_target':[224,294,3],'PCB':{'center':[0,149],'size':[140,120,1.6],'bottom_z':52,'post_centers':[[-66,93],[66,93],[-66,205],[66,205]],'orientation':'M06 unchanged'},'motor':{'nominal_axle_y':119,'nominal_axle_z':18.65,'nominal_wheel_centers_x':[-86,86],'envelope_y':[102.8,178.282],'source':'FIT0450 official reference geometry; shift inward26 and rearward52 from M06','front_cover_to_post_gap':4,'inner_plug_clearance':30},'power':{'battery_frame':[10.4,230.2,92.6,57.6],'converter_frame':[-103,235,79,48],'center_corridor_width':34.4,'nominal_frame_bottom_z':3,'hardware_bearing_z':5.4,'adjustment':'Aim for +/-2 lateral; revise outer locator geometry after trial. Not a validated travel range.'},'caster':{'center':[0,204],'saddle_box':[-32,181,64,46],'hardware_status':'Height/flange unmeasured; rearward stability must be checked with actual masses'},'phone':{'example':[-82.5,45,165,12],'seat_z':18,'example_height':75,'back_height':65,'lens_status':'Must clear front Tag top or central gap for each phone'},'front_sensors':{'x':[-32.8,0,32.8],'pcb_y':5,'rear_plug_reserve':[7.5,27.5]},'tags':{'all_carrier_size':68.5,'front_plane_y':32,'side_center_y':240,'rear_plane_y':296,'fit':'Preserve original 69 slot and full lip section','new_prints':'Side/rear small carriers need their own IDs; do not scale existing large Tags'},'UWB':{'centers':[[-92,195],[92,195]],'board_bottom_z':90,'antenna_top_z':140.5},'not_validated':['3D collisions','Physical fit','Ground clearance/hub offset','Stability/loaded centre of gravity','Phone optics','FOV and Tag detection range','Cable bend radius','Populated PCB heights']}
(P/'layout_dimensions.json').write_text(json.dumps(data,indent=2))
print('Wrote dimensioned 2D top and side sketches; no CAD or printer operations.')
