"""Verify exported meshes and render assembly previews from the actual CAD mesh."""
import json
from pathlib import Path
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT=Path(__file__).resolve().parent
checks=[]
for p in sorted((ROOT/'stl').glob('*.stl')):
    m=trimesh.load_mesh(p,process=True)
    checks.append(dict(file=p.name,watertight=bool(m.is_watertight),winding_consistent=bool(m.is_winding_consistent),
        components=len(trimesh.graph.connected_components(m.face_adjacency,nodes=np.arange(len(m.faces)),min_len=1)),positive_volume=bool(m.volume>0),
        fits_A2L=bool(np.all(m.extents<=np.array([330,320,325]))),bounds_mm=m.extents.tolist()))
(ROOT/'mesh_checks.json').write_text(json.dumps(checks,indent=2))
print(json.dumps(checks,indent=2))
scene=json.loads((ROOT/'assembly_mesh.json').read_text())
colors={'structure':'#577a8d','cover':'#d7e3e8','phone':'#e7a34f','running':'#536876','sensors':'#518c82','reference':'#384751','clearance':'#2b897b'}
def render(filename,azim,elev,open_cover=False):
    fig=plt.figure(figsize=(13,10),facecolor='#f4f5f7');ax=fig.add_subplot(111,projection='3d')
    ax.set_facecolor('#f4f5f7')
    for obj in scene:
        if obj['group']=='clearance':continue
        if open_cover and obj['group'] in ['cover','phone','sensors']:continue
        if open_cover and obj['name'] in ['REF_phone','REF_phone_main_lens','REF_uwb_-1','REF_uwb_1']:continue
        vs=np.array(obj['vertices']).reshape(-1,3);ix=np.array(obj['indices']).reshape(-1,3)
        color=colors[obj['group']]
        if 'mainboard' in obj['name'] or 'REF_uwb' in obj['name']:color='#248c6e'
        if 'lens' in obj['name']:color='#3a91bf'
        if 'motor' in obj['name']:color='#d2b047'
        if 'battery' in obj['name']:color='#4c5060'
        if 'phone'==obj['name'].removeprefix('REF_'):color='#8d9aa8'
        coll=Poly3DCollection(vs[ix],facecolors=color,linewidth=0,shade=True,lightsource=matplotlib.colors.LightSource(azdeg=310,altdeg=55))
        ax.add_collection3d(coll)
    ax.set_xlim(-150,150);ax.set_ylim(-145,145);ax.set_zlim(-50,250)
    ax.set_box_aspect((300,290,300));ax.view_init(elev=elev,azim=azim);ax.set_axis_off()
    fig.suptitle('ECE445  |  R01 FIT PROTOTYPE',fontsize=19,fontweight='medium',x=.12,ha='left',y=.96,color='#243743')
    fig.text(.12,.905,'65 x 25 mm wheels  /  removable cover  /  camera-centered phone carriage',fontsize=11,color='#465968')
    fig.text(.12,.065,'Motor saddles, hub position and phone lens offset require physical fit checks.',fontsize=11,color='#465968')
    plt.subplots_adjust(left=0,right=1,bottom=.07,top=.9)
    fig.savefig(ROOT/filename,dpi=150);plt.close(fig)
render('assembly_preview.png',-55,24)
render('rear_preview.png',130,23)
render('open_chassis_preview.png',-65,65,True)
