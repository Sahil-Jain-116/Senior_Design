"""Dimensioned XY section of the actual exported ToF clamp atZ25."""
from pathlib import Path
import numpy as np,trimesh,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as Patch
from shapely.geometry import Polygon,box
P=Path(__file__).parent
m=trimesh.load_mesh(next((P/'stl_assembly').glob('01_*.stl')))
path=m.section(plane_origin=[0,0,25],plane_normal=[0,0,1]);g=Polygon()
for ring in path.discrete:
    q=Polygon([(v[0]-94.2,v[1]-8) for v in ring])
    if q.area>1e-8:g=g.symmetric_difference(q)
g=g.buffer(0).intersection(box(-16,-.1,16,6.1))
fig,ax=plt.subplots(figsize=(12,4.8));fig.patch.set_facecolor('#f7f9fc');ax.set_facecolor('#f7f9fc')
for q in (g.geoms if hasattr(g,'geoms') else [g]):
    if q.geom_type!='Polygon':continue
    ax.add_patch(Patch(np.array(q.exterior.coords),facecolor='#6696ba',edgecolor='#28445b',linewidth=1.2))
    for hole in q.interiors:ax.add_patch(Patch(np.array(hole.coords),facecolor='#f7f9fc',edgecolor='#28445b'))
def dim(a,b,label,text):
    ax.annotate('',a,b,arrowprops=dict(arrowstyle='<->',color='#243f56',lw=1.3));ax.text(*text,label,ha='center',va='center',fontsize=12,color='#243f56')
dim((-12.9,-1),(12.9,-1),'25.8 mm net width',(0,-1.7))
for xx in [-12.9,12.9]:ax.plot([xx,xx],[-1.2,3],color='#8b9ba8',lw=.7)
dim((-17,2.3),(-17,3.7),'1.4 mm',(-19,3))
for yy in [2.3,3.7]:ax.plot([-17.3,-12.9],[yy,yy],color='#8b9ba8',lw=.7)
ax.annotate('Rear capture lips: +1 mm inward each',xy=(11.45,4.05),xytext=(0,8),ha='center',fontsize=12,arrowprops=dict(arrowstyle='->',color='#243f56'))
ax.text(0,6.7,'REAR / CONNECTOR SIDE',ha='center',fontsize=10,color='#657785')
ax.text(0,.7,'FRONT / SENSOR FACE',ha='center',fontsize=10,color='#657785')
ax.set_xlim(-21,18);ax.set_ylim(-3,9.5);ax.set_aspect('equal');ax.axis('off')
fig.suptitle('ToF clamp | actual STL section at Z = 25 mm',fontsize=17,fontweight='bold')
fig.text(.5,.04,'Experimental tight fit: 1.4 mm slot against nominal 1.5 mm PCB reference.',ha='center',fontsize=10,color='#657785')
fig.tight_layout(rect=(0,.08,1,.93));fig.savefig(P/'review_tof_slot.png',dpi=160);plt.close(fig)
