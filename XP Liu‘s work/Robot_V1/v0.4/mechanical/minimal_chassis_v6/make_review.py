"""Render exported part geometry and a dimensioned assembly-interface diagram."""
from pathlib import Path
import numpy as np,trimesh,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
P=Path(__file__).parent
fig=plt.figure(figsize=(15,9),facecolor='#f5f7fa')
gs=fig.add_gridspec(2,2,width_ratios=[1.2,1],hspace=.38,wspace=.2)
ax=fig.add_subplot(gs[:,0],projection='3d')
for stem,col,dz in [('01_BASE_flat_integral','#91b3ca',0),('06_TAG_FRAME_one_piece_lift_off','#abb2bb',75),('04_PHONE_left_sliding_jaw','#ea9a57',0),('04_PHONE_right_sliding_jaw','#ea9a57',0)]:
    m=trimesh.load_mesh(P/'stl_review_only'/(stem+'.stl'))
    v=m.triangles.copy();v[:,:,[0,1]]-=np.array([127,145]);v[:,:,2]+=dz
    poly=Poly3DCollection(v,facecolor=col,edgecolor='#3e4853',linewidth=.12,alpha=1)
    ax.add_collection3d(poly)
ax.set(xlim=(-150,150),ylim=(-165,175),zlim=(0,200))
ax.set_box_aspect((300,340,200));ax.view_init(24,-55);ax.set_axis_off()
ax.set_title('ONE SHELL: ring + all Tag uprights + rails\nLift shown75 mm; existing Tag panels omitted',fontsize=12,pad=12)
ax.text2D(.05,.1,'Blue: chassis with integral shell seats\nOrange: taller, adjustable phone shoes\nOther hardware omitted for clarity',transform=ax.transAxes,fontsize=10)
bx=fig.add_subplot(gs[0,1])
def rect(ax,x,y,w,h,c):ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor='#253443',lw=1.2))
rect(bx,119,0,16.4,3,'#91b3ca')
rect(bx,121,3,3.7,21,'#91b3ca')
rect(bx,125,3.3,4,2,'#abb2bb');rect(bx,125,5.3,2.5,20.7,'#abb2bb')
rect(bx,128,3,7.4,1.25,'#abb2bb')
rect(bx,120.8,14.125,6.9,1.75,'#e3a138')
for xx in [120.3,127.7]:rect(bx,xx,13.5,.5,3,'#e3a138')
bx.annotate('1.75 filament in2.1 bore\nShort pin; end stops required',(124,15),(114,31),arrowprops={'arrowstyle':'->'},fontsize=10)
bx.annotate('Shell tongue: integral\nwith the entire outer shell',(126.5,22),(129.5,26),arrowprops={'arrowstyle':'->'},fontsize=10)
bx.annotate('Chassis carries the load\nthrough broad bearing ears',(132,3),(128,-7),arrowprops={'arrowstyle':'->'},fontsize=10)
bx.set(xlim=(114,145),ylim=(-10,36),xlabel='X (mm)',ylabel='Z (mm)');bx.grid(alpha=.15);bx.set_title('INNER PIN JOINT - SECTION SCHEMATIC',fontsize=11)
cx=fig.add_subplot(gs[1,1])
rect(cx,-125,0,39,3,'#91b3ca');rect(cx,-119,3,29,15,'#ea9a57');rect(cx,-96,18,4,65,'#ea9a57');rect(cx,-116,18,3,6,'#ea9a57')
rect(cx,-112,18,12,75,'#b4c9e1')
rect(cx,-125,3,5.7,4,'#91b3ca');rect(cx,-89.7,3,3.7,4,'#91b3ca')
cx.plot([-125.2,-85.8],[5,5],color='#b87512',lw=2)
for yy in [-125.7,-85.8]:rect(cx,yy,3.5,.5,3,'#e3a138')
cx.annotate('',(-87,18),(-87,83),arrowprops={'arrowstyle':'<->'})
cx.text(-85,50,'65 mm\nback support',va='center',fontsize=10)
cx.axhline(53,color='#7c8797',ls=':',lw=1);cx.text(-123,55,'Previous top Z53',fontsize=9)
cx.text(-123,97,'Example phone; soft retention still required',fontsize=9)
cx.set(xlim=(-129,-71),ylim=(-4,105),xlabel='Y (mm)',ylabel='Z (mm)');cx.grid(alpha=.15);cx.set_title('PHONE BACK TOP Z83; INDEX PITCH5 mm',fontsize=11)
fig.suptitle('M06 | Integral Tag shell + filament-pin interfaces',fontsize=19,fontweight='bold',y=.98)
fig.text(.05,.025,'11 printed parts. Nominal fit only; actual pin heads, clearances, phone camera and print fit require physical verification.',fontsize=10)
fig.savefig(P/'assembly_review.png',dpi=160,bbox_inches='tight');fig.savefig(P/'assembly_review.svg',bbox_inches='tight')
print('assembly_review.png / .svg saved')
