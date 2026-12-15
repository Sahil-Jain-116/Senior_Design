"""Nominal ground-contact layout; no assumed component masses or claimed COM."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon
P=Path(__file__).parent
fig,ax=plt.subplots(figsize=(7.5,9),facecolor='#f6f8fb');ax.set_facecolor('#f6f8fb')
ax.add_patch(Rectangle((-116,0),232,300,fill=False,edgecolor='#405366',lw=2))
ax.add_patch(Polygon([(-86,119),(86,119),(0,204)],facecolor='#b4dbcb',edgecolor='#348268',alpha=.8,lw=2))
ax.add_patch(Rectangle((-82.5,45),165,12,facecolor='#b4c5df',edgecolor='#49658b'))
ax.text(0,39,'PHONE center: y = 51',ha='center',fontsize=11)
ax.add_patch(Rectangle((-98.2,237.5),83.6,43,facecolor='#b9a6c9',edgecolor='#72508d'))
ax.text(-56.4,259,'BATTERY',ha='center',va='center',fontsize=10)
ax.add_patch(Rectangle((27,239.5),70,39,facecolor='#e3c698',edgecolor='#9c7843'))
ax.text(62,259,'CONVERTER',ha='center',va='center',fontsize=9)
for x in [-86,86]:
    ax.add_patch(Rectangle((x-12.5,86.5),25,65,facecolor='#68717c',alpha=.8))
    ax.scatter(x,119,color='#173f37',s=55,zorder=4)
ax.scatter(0,204,color='#173f37',s=75,zorder=4)
ax.annotate('CASTER target\ny = 204',xy=(0,204),xytext=(38,213),arrowprops=dict(arrowstyle='->'),fontsize=11)
ax.text(0,105,'DRIVE AXLE: y = 119',ha='center',fontsize=10)
ax.text(0,151,'Nominal support\ntriangle',ha='center',fontsize=11,color='#1f5c48')
ax.annotate('',xy=(-105,204),xytext=(-105,259),arrowprops=dict(arrowstyle='<->',color='#72508d'))
ax.text(-109,232,'55 mm',rotation=90,va='center',ha='right',fontsize=10,color='#72508d')
ax.set_xlim(-135,135);ax.set_ylim(315,-15);ax.set_aspect('equal')
ax.set_xlabel('Left / right position from centerline (mm)');ax.set_ylabel('Distance aft of shell front (mm)')
ax.set_title('Current chassis: support wheel ahead of battery',fontsize=13,pad=16)
fig.text(.5,.025,'Caster contact and wheel hub offsets are provisional.\nMasses are unknown: no center-of-mass point is asserted.',ha='center',fontsize=10,color='#73573d')
fig.tight_layout(rect=(0,.07,1,1));fig.savefig(P/'support_triangle_review.png',dpi=150);plt.close(fig)
(P/'support_layout_review.json').write_text(json.dumps(dict(origin='Shell front center; x lateral, y rearward; mm',nominal_contact_points_mm=[[-86,119],[86,119],[0,204]],nominal_caster_ball_center_source='Center of38x38 chassis caster aperture; hardware flange/contact not verified',battery_envelope_center_mm=[-56.4,259],converter_envelope_center_mm=[62,259],phone_envelope_center_mm=[0,51],nominal_support_half_width_equation='86*(204-y)/85 for119<=y<=204',mass_data='Unavailable; static/dynamic stability not validated',model_modified=False),indent=2))
