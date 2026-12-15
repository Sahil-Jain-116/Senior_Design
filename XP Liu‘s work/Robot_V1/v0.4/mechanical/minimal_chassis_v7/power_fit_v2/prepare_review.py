from pathlib import Path
import json,trimesh,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
P=Path(__file__).parent;M=P.parent.parent
(P/'stl_print_oriented').mkdir(exist_ok=True);(P/'print_projects').mkdir(exist_ok=True)
audit=[];parts=[];meshes=[]
for i,path in enumerate(sorted((P/'stl').glob('*.stl'))):
    mesh=trimesh.load_mesh(path);assert mesh.is_watertight and mesh.is_volume and len(mesh.split())==1,path.name
    mesh.apply_translation(-mesh.bounds[0]);mesh.export(P/'stl_print_oriented'/path.name);meshes.append(mesh)
    pos=[65+i*110,130,0];parts.append({'part':path.stem,'min':pos,'max':(np.array(pos)+mesh.extents).tolist()})
    audit.append({'part':path.stem,'size_mm':mesh.extents.tolist(),'closed_single_solid':True,'volume_mm3':mesh.volume})
(P/'mesh_audit.json').write_text(json.dumps(audit,indent=2));(P/'plate_layout.json').write_text(json.dumps({'POWER_FIT_V2_A2L':parts},indent=2))
source=(M/'minimal_chassis_v2/bambu_projects.py').read_text().replace('OUT=Path(__file__).parent','OUT=Path('+repr(str(P))+')').replace("OUT.parent/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'",repr(str(M/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf'))).replace('M02','POWER FIT V2')
source=source.replace("settings['brim_width']='5' if '01_CHASSIS' in name else '3'","settings['brim_width']='0'; settings['brim_type']='no_brim'; settings['enable_support']='0'")
exec(compile(source,'a2l_packager','exec'))
meshes=[trimesh.load_mesh(path) for path in sorted((P/'stl_print_oriented').glob('*.stl'))]
fig=plt.figure(figsize=(12,5),facecolor='white')
for i,(mesh,label,col) in enumerate(zip(meshes,['Battery locating frame\n84.6 x43.6 opening | 16 cable exit','Converter short-end latch\n70 x39 plate | 1.5 capture gap'],['#7da9bb','#d8a36a'])):
    ax=fig.add_subplot(1,2,i+1,projection='3d');ax.add_collection3d(Poly3DCollection(mesh.triangles,facecolor=col,edgecolor='#37434a',linewidth=.25))
    w,h,z=mesh.extents;ax.set(xlim=(-5,w+5),ylim=(-5,h+5),zlim=(-1,12));ax.set_box_aspect((w+10,h+10,13));ax.view_init(33,-55);ax.set_axis_off();ax.set_title(label,fontsize=13)
fig.suptitle('POWER FIT V2 | Two flat-print trial parts',fontsize=17)
fig.text(.5,.03,'Battery: two chassis ties. Converter: insert fixed end, press latch end; pull tab to release. Physical fit pending.',ha='center',fontsize=10)
fig.tight_layout(rect=[0,.08,1,.93]);fig.savefig(P/'power_fit_review.png',dpi=160)
print(json.dumps(audit,indent=2))
