"""Engineering review images from exported geometry, not concept illustrations."""
from pathlib import Path
import trimesh,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
P=Path(__file__).parent
palette={'01':'#c4d3df','02':'#efad55','07':'#e5953d','03':'#a5b8cc','04':'#5dabc5','05':'#98b6a6','06':'#edf0ed','08':'#876e9d','09':'#b59b6e','10':'#94733d'}
parts=[]
for path in sorted((P/'stl_assembly').glob('*.stl')):parts.append((path.stem,trimesh.load_mesh(path),palette[path.stem[:2]],1))
refs=[]
for path in sorted((P/'reference_stl').glob('*.stl')):
    n=path.stem
    if n.startswith(('REF_CLEAR','REF_PIN')) or 'packaging_envelope' in n:continue
    color='#4b5159';alpha=1
    if 'PCB_ACTUAL' in n:color='#397456'
    elif 'TAG_' in n:color='#d6dbe1';alpha=.6
    elif 'CONVERTER' in n:color='#a9b1b8'
    elif 'PHONE' in n:color='#35475a';alpha=.8
    elif 'FIT0450' in n:color='#9eabb2'
    elif 'UWB' in n:color='#477f63'
    refs.append((n,trimesh.load_mesh(path),color,alpha))
def draw(name,hardware=False,top=False):
    fig=plt.figure(figsize=(14,11),facecolor='#f6f8fb');ax=fig.add_subplot(111,projection='3d',computed_zorder=True)
    ax.set_facecolor('#f6f8fb')
    triangles=[];colors=[]
    light=np.array([.3,-.5,1]);light=light/np.linalg.norm(light)
    for n,m,color,alpha in parts+(refs if hardware else []):
        triangles.append(m.triangles)
        rgba=np.tile(to_rgba(color),(len(m.faces),1));rgba[:,:3]*=(.55+.45*np.abs(m.face_normals@light))[:,None];rgba[:,3]=alpha;colors.append(rgba)
    ax.add_collection3d(Poly3DCollection(np.concatenate(triangles),facecolors=np.concatenate(colors),edgecolors='none',zsort='average'))
    ax.set_xlim(0,254);ax.set_ylim(-5,315);ax.set_zlim(-16,151);ax.set_box_aspect((254,320,167));ax.view_init(elev=90 if top else 32,azim=-90 if top else -63);ax.set_proj_type('ortho');ax.set_axis_off()
    fig.text(.05,.94,'M08  |  232 x 300 mm',fontsize=24,fontweight='bold',color='#21384c')
    fig.text(.05,.905,'Actual exported geometry / '+('hardware reference assembly' if hardware else '7 printed components'),fontsize=13,color='#52697b')
    fig.text(.05,.045,'FRONT: ToF / camera; phone supports removed     |     CENTER: battery     |     REAR: PCB over converter',fontsize=12,color='#52697b')
    fig.text(.05,.022,'20 mm measured caster; integral motor snaps; 1.5 mm PCB hooks. New retention needs a physical fit trial.',fontsize=10,color='#52697b')
    plt.subplots_adjust(left=0,right=1,bottom=.06,top=.9);fig.savefig(P/name,dpi=150);plt.close(fig)
draw('review_printed_parts.png');draw('review_assembly.png',True);draw('review_top.png',True,True)
