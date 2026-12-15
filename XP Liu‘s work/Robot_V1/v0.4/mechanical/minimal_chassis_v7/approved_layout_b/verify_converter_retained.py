"""Verify retained converter clips against the prior native export and show sections."""
from pathlib import Path
import json, numpy as np, trimesh, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from shapely.geometry import Polygon, LineString, box
P=Path(__file__).parent
name='09_CONVERTER_V4_integral_dual_end_clips.stl'
m=trimesh.load_mesh(P/'stl_assembly'/name)
old=trimesh.load_mesh(P.parent/'assembly_trial_low/stl_assembly'/name)
def canonical(mesh):
    a=np.round(mesh.vertices-mesh.bounds.mean(axis=0),3)
    return a[np.lexsort((a[:,2],a[:,1],a[:,0]))]
assert canonical(m).shape==canonical(old).shape
assert np.max(np.abs(canonical(m)-canonical(old)))<.002
rows=[];sections=[]
for y in [196,224]:
    s=m.section(plane_origin=[0,y,0],plane_normal=[0,1,0]);g=Polygon()
    for ring in s.discrete:g=g.symmetric_difference(Polygon(ring[:,[0,2]]))
    g=g.buffer(0);sections.append(g)
    for x in [92.25,161.75]:
        # Plate bearing plane is Z5.4; the arm relief is open below its edge.
        free=LineString([(x,5.4),(x,7)]).difference(g)
        gap=max(a.length for a in free.geoms) if hasattr(free,'geoms') else free.length
        assert abs(gap-1.2)<.02,(x,y,gap)
        rows.append(dict(x_mm=x,y_mm=y,metal_capture_gap_mm=gap))
report=dict(geometry_matches_previous_V4=True,geometry_change='Rigid relocation only',short_end_arms=2,corner_capture_lips=4,measurements=rows)
(P/'converter_retention_verification.json').write_text(json.dumps(report,indent=2))
fig,axs=plt.subplots(1,2,figsize=(11,4.8),facecolor='#f6f8fb')
for ax,limits,title in zip(axs,[(88,98),(156,166)],['Left short-end clip','Right short-end clip']):
    ax.set_facecolor('#f6f8fb');g=sections[0].intersection(box(limits[0],2,limits[1],11))
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if not isinstance(q,Polygon):continue
        a=np.array(q.exterior.coords);ax.fill(a[:,0],a[:,1],color='#d7b575',ec='#886c3c')
        for ring in q.interiors:
            a=np.array(ring.coords);ax.fill(a[:,0],a[:,1],color='#f6f8fb')
    ax.add_patch(Rectangle((92,5.4),70,1,facecolor='#8a9ca9',edgecolor='#435565'))
    tip=92.5 if limits[0]<100 else 161.5
    ax.annotate('Capture lip retained',xy=(tip,6.8),xytext=(sum(limits)/2,10),ha='center',arrowprops=dict(arrowstyle='->'))
    ax.set(xlim=limits,ylim=(2,11),title=title,xlabel='Assembly X (mm)',ylabel='Height (mm)');ax.set_aspect('equal');ax.grid(alpha=.15)
fig.suptitle('CONVERTER V4 | actual exported clip sections',fontweight='bold',fontsize=15)
fig.text(.08,.045,'Gold: printed seat and clips. Grey: 1 mm metal plate. Both end clips and all four corner lips remain.',fontsize=10)
fig.tight_layout(rect=[0,.1,1,.93]);fig.savefig(P/'review_converter_clips.png',dpi=160)
print(json.dumps(report))
