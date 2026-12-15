"""Packaging proposal only. Preserves final native CAD; no printer actions."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon
P=Path(__file__).parent
fig,(ax,side)=plt.subplots(1,2,figsize=(13,8),gridspec_kw={'width_ratios':[1.2,1]},facecolor='#f6f8fb')
for a in [ax,side]:a.set_facecolor('#f6f8fb')
def box(a,x,y,w,h,color,label,alpha=.8,ls='-'):
    a.add_patch(Rectangle((x,y),w,h,facecolor=color,edgecolor='#465365',alpha=alpha,lw=1.3,linestyle=ls))
    if label:a.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=9)
box(ax,-116,0,232,300,'#f6f8fb','',1)
ax.add_patch(Polygon([[-86,119],[86,119],[0,255]],color='#b3dcca',alpha=.4))
box(ax,-82.5,45,165,12,'#9bb3ce','PHONE: unchanged')
for x in [-32.8,0,32.8]:box(ax,x-14,3,28,6,'#c4cbd4','',1)
ax.text(0,23,'ToF / ESP / ToF: unchanged',ha='center',fontsize=9)
for s in [-1,1]:
    box(ax,s*86-12.5,86.5,25,65,'#777f89','')
    box(ax,-78.3 if s<0 else 33.91,102.8,44.39,75.48,'#e4bb84','MOTOR',.55)
    ax.scatter(s*86,119,color='#214f43',s=35)
box(ax,-28.8,56.7,57.6,92.6,'#c4b2d8','',.65)
box(ax,-21.5,61.2,43,83.6,'#a88bbf','BATTERY\n43 x 84',.7)
box(ax,-70,154,140,120,'#85b49b','',.3,'--')
ax.text(0,169,'PCB 140 x 120\nsame orientation',ha='center',va='center',fontsize=9)
box(ax,-39.6,181,79.2,48,'#dfbf87','CONVERTER\nunder PCB',.8)
box(ax,-32,232,64,46,'#acbdca','CASTER SADDLE\nunder PCB',.6)
ax.scatter(0,255,s=55,color='#214f43')
for x in [-89,95]:box(ax,x,246,1.6,32,'#3f886b','',1)
ax.text(0,287,'Rear camera / Tag interfaces retained',ha='center',fontsize=9)
ax.annotate('Drive axle y=119',xy=(86,119),xytext=(22,92),fontsize=9,arrowprops={'arrowstyle':'->'})
ax.set_xlim(-130,130);ax.set_ylim(310,-8);ax.set_aspect('equal');ax.set_xlabel('Lateral position (mm)');ax.set_ylabel('Distance aft of shell front (mm)')
ax.set_title('B: central battery + rear PCB',fontsize=13)
box(side,0,0,300,3,'#b8c7d4','',1)
box(side,45,18,12,75,'#9bb3ce','')
side.text(51,97,'Phone',ha='center',fontsize=10)
box(side,61.2,5.4,83.6,71,'#a88bbf','Battery\nupright',.7)
box(side,154,52,120,1.51,'#3f886b','',1)
side.text(214,58,'PCB underside stays Z=52',ha='center',fontsize=10)
box(side,185.5,5.4,39,32,'#dfbf87','Converter\n32* high',.8)
box(side,232,3,46,10.15,'#acbdca','',.8)
side.scatter(255,-13.85,s=55,color='#214f43');side.plot([0,300],[-13.85,-13.85],color='#5d7069',ls=':')
side.annotate('Caster y=255\ncontact provisional',xy=(255,-13.85),xytext=(200,-36),ha='center',fontsize=9,arrowprops={'arrowstyle':'->'})
side.set_xlim(-5,305);side.set_ylim(-45,106);side.set_aspect('equal');side.set_xlabel('Distance aft of shell front (mm)');side.set_ylabel('Height above chassis underside (mm)');side.set_title('Side packaging envelopes',fontsize=13)
fig.suptitle('PROPOSED LAYOUT ONLY | 232 x 300 mm | native CAD unchanged',fontsize=16,fontweight='bold')
fig.text(.5,.055,'Battery center is16 mm ahead of drive axle: weight balance still needs measurement.\n* Converter32 mm height is an existing provisional envelope; cables, removal access and all collisions need native verification.',ha='center',fontsize=10,color='#73583d')
fig.tight_layout(rect=(0,.11,1,.94));fig.savefig(P/'layout_b_proposal.png',dpi=150);plt.close(fig)
(P/'layout_b_proposal.json').write_text(json.dumps(dict(status='Proposal only; not modeled or print-ready',origin='shell front center; y aft',dimensions_mm=dict(overall=[232,300],battery_frame=[57.6,92.6],conservative_motor_gap=67.8275,battery_center_y=103,drive_axle_y=119,pcb_y_range=[154,274],pcb_z=52,pcb_and_uwb_translation_y=65,converter_center_y=205,converter_height_provisional=32,caster_center_y=255),unverified=['Actual component masses and total center of mass','Battery insertion and release motion','Populated converter height, terminals, thermal and service clearance','Shifted PCB/UWB/shell service envelopes','Caster flange and actual ground contact']),indent=2))
