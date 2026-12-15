"""Measure the four native-export clip sections and render an actual section."""
from pathlib import Path
import trimesh,numpy as np,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from shapely.geometry import Polygon,LineString,box
P=Path(__file__).parent
m=trimesh.load_mesh(next((P/'stl_assembly').glob('01_*.stl')))
def sec(y):
    s=m.section(plane_origin=[0,y,0],plane_normal=[0,1,0]);g=Polygon()
    for ring in s.discrete:
        q=Polygon(ring[:,[0,2]])
        if q.area>1e-8:g=g.symmetric_difference(q)
    return g.buffer(0)
rows=[]
for side in [-1,1]:
    for y in [165,273]:
        g=sec(y);x=58.2 if side<0 else 195.8
        free=LineString([(x,51),(x,55)]).difference(g)
        pieces=list(free.geoms) if hasattr(free,'geoms') else [free]
        gap=max(a.length for a in pieces)
        assert abs(gap-1.7)<.02,(side,y,gap)
        aa,bb=(47,52) if side<0 else (202,207)
        # Exclude the sloped load-bearing post, which passes through X52 below Z40.
        obsolete_arm=box(aa,40,bb,47).intersection(g).area
        assert obsolete_arm<.001,(side,y,obsolete_arm)
        tip_x=58.5 if side<0 else 195.5
        assert abs(g.intersection(LineString([(55,54),(59,54)]) if side<0 else LineString([(195,54),(199,54)])).length-3.3)<.02
        rows.append(dict(side=side,section_y_mm=y,seat_to_lip_mm=gap,obsolete_arm_area_mm2=obsolete_arm,hook_tip_x_mm=tip_x))
(P/'pcb_snap_section_verification.json').write_text(json.dumps(rows,indent=2))
g=sec(165).intersection(box(51,40,71,59));polys=list(g.geoms) if hasattr(g,'geoms') else [g]
fig,ax=plt.subplots(figsize=(9,9),facecolor='#f6f8fb');ax.set_facecolor('#f6f8fb')
for q in polys:
    if not isinstance(q,Polygon):continue
    a=np.asarray(q.exterior.coords);ax.fill(a[:,0],a[:,1],color='#96b4c9',edgecolor='#36556b',lw=1.2)
    for ring in q.interiors:
        a=np.asarray(ring.coords);ax.fill(a[:,0],a[:,1],color='#f6f8fb')
ax.add_patch(Rectangle((57,52),12,1.51,facecolor='#4b986c',edgecolor='#285a3d',label='Actual imported PCB substrate'))
ax.annotate('1.5 mm capture + insertion ramp',xy=(57,55),xytext=(59,57.6),arrowprops=dict(arrowstyle='->'),fontsize=11)
ax.annotate('1.7 mm seat-to-lip gap',xy=(57.3,52.85),xytext=(60,49),arrowprops=dict(arrowstyle='->'),fontsize=11)
ax.annotate('Existing tall post flexes',xy=(60,44),xytext=(53,41),arrowprops=dict(arrowstyle='->'),fontsize=11)
ax.set_xlim(51,72);ax.set_ylim(40,59);ax.set_aspect('equal');ax.set_xlabel('Native lateral X (mm)');ax.set_ylabel('Height above floor underside (mm)')
ax.grid(alpha=.15);ax.legend(loc='lower left',fontsize=10)
fig.suptitle('M08 DEEPER POST-TOP HOOK | actual mesh section',fontsize=15,fontweight='bold',color='#21384c')
fig.text(.08,.018,'No separate spring arms or release tabs. Whole-post flex and fit require a physical trial.',fontsize=10,color='#52697b')
plt.tight_layout(rect=[0,.08,1,.95]);fig.savefig(P/'review_pcb_snap_section.png',dpi=160)
print(json.dumps(rows))
