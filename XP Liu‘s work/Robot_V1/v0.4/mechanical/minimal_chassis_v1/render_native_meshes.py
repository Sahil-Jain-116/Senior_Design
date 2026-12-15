"""Independent preview of Fusion-exported native geometry; not a screenshot."""
from pathlib import Path
import json,numpy as np,trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
OUT=Path(__file__).parent
fig=plt.figure(figsize=(15,10));ax=fig.add_subplot(111,projection='3d')
records=[]
colors={'01':'#c3cbd4','02':'#e9af4e','03':'#95a5b8','04':'#87acd9','05':'#7caeaa'}
for path in sorted((OUT/'stl_review_only').glob('*.stl')):
    mesh=trimesh.load_mesh(path)
    records.append({'name':path.name,'watertight':bool(mesh.is_watertight),'components':len(mesh.split()),'bounds_mm':mesh.bounds.tolist(),'volume_mm3':float(mesh.volume)})
    collection=Poly3DCollection(mesh.triangles,facecolors=colors.get(path.name[:2],'#a8b2c1'),edgecolors='#475569',linewidths=.10,alpha=1)
    ax.add_collection3d(collection)
motor=OUT/'sources/FIT0450_from_Fusion.stl'
if motor.exists():
    raw=trimesh.load_mesh(motor)
    persisted=json.loads((OUT/'fusion_reopen_check.json').read_text())
    for o in persisted['occurrences']:
        if not o['name'].startswith('REF_'):continue
        mesh=raw.copy();m=np.array(o['transform']).reshape(4,4);m[:3,3]*=10;mesh.apply_transform(m)
        ax.add_collection3d(Poly3DCollection(mesh.triangles,facecolors='#d4a327',edgecolors='#51451f',linewidths=.06))
ax.set(xlim=(-5,259),ylim=(-5,310),zlim=(0,145),xlabel='Fusion X (mm)',ylabel='Fusion Y (mm)',zlabel='Z above underside (mm)')
ax.set_box_aspect((254,305,145));ax.view_init(elev=32,azim=-63)
ax.set_proj_type('ortho');ax.grid(alpha=.15)
fig.suptitle('M01B | NEW NATIVE CHASSIS + OFFICIAL FIT0450 REFERENCES',fontsize=16,weight='bold')
fig.text(.08,.07,'254 x305 mm deck | 8 printed components modeled | vendor motor poses persisted in Fusion archive\nMortise shoulders + replaceable1.75 filament retention pins. Review geometry only; hardware fit and shell remain open.',fontsize=11)
fig.tight_layout(rect=(0,.10,1,.94));fig.savefig(OUT/'native_geometry_preview.png',dpi=150)
(OUT/'mesh_audit.json').write_text(json.dumps(records,indent=2))
print(json.dumps({'parts':len(records),'watertight':all(r['watertight'] for r in records),'single_component':all(r['components']==1 for r in records),'total_solid_volume_mm3':sum(r['volume_mm3']for r in records)},indent=2))
