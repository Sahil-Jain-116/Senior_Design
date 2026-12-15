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
    fig.text(.05,.94,'M07B  |  232 x 300 mm',fontsize=24,fontweight='bold',color='#21384c')
    fig.text(.05,.905,'Actual exported geometry / '+('hardware reference assembly' if hardware else '13 printed components'),fontsize=13,color='#52697b')
    fig.text(.05,.045,'FRONT: phone + ToF / camera     |     CENTER: battery     |     REAR: PCB over converter',fontsize=12,color='#52697b')
    fig.text(.05,.022,'Fit-review model. Caster, wheel hub offset and physical wiring still require a hardware trial.',fontsize=10,color='#52697b')
    plt.subplots_adjust(left=0,right=1,bottom=.06,top=.9);fig.savefig(P/name,dpi=150);plt.close(fig)
draw('review_printed_parts.png');draw('review_assembly.png',True);draw('review_top.png',True,True)
fig=plt.figure(figsize=(14,6),facecolor='#f6f8fb')
for j,(prefixes,title) in enumerate([(('08_',),'Battery: internal length83.8 / width43.5'),(('09_','10_'),'Converter: integral dual-end clips')],1):
    ax=fig.add_subplot(1,2,j,projection='3d');ax.set_facecolor('#f6f8fb');allv=[]
    for n,mesh,color,alpha in parts:
        if not n.startswith(prefixes):continue
        m=mesh.copy()
        if n.startswith('10_'):m.apply_translation([15,0,10])
        allv.append(m.vertices)
        rgba=np.tile(to_rgba(color),(len(m.faces),1));light=np.array([.3,-.5,1]);light/=np.linalg.norm(light);rgba[:,:3]*=(.55+.45*np.abs(m.face_normals@light))[:,None]
        ax.add_collection3d(Poly3DCollection(m.triangles,facecolors=rgba,edgecolors='none'))
    vv=np.concatenate(allv);lo=vv.min(axis=0);hi=vv.max(axis=0);ex=hi-lo
    ax.set_xlim(lo[0]-5,hi[0]+5);ax.set_ylim(lo[1]-5,hi[1]+5);ax.set_zlim(0,max(25,hi[2]+5));ax.set_box_aspect((ex[0]+10,ex[1]+10,max(25,hi[2]+5)));ax.view_init(30,-70);ax.set_proj_type('ortho');ax.set_axis_off();ax.set_title(title,fontsize=14)
fig.suptitle('RETAINED POWER FIT V4 - actual exported geometry',fontsize=19)
fig.text(.06,.04,'Battery:83.8 x43.5 cavity; tie slots and wire exit retained.',fontsize=11)
fig.text(.53,.04,'Integral clips;1.2 mm metal gap; original chassis pins retained.',fontsize=11)
plt.subplots_adjust(left=0,right=1,bottom=.1,top=.85);fig.savefig(P/'review_power_v4.png',dpi=150);plt.close(fig)
print('Rendered three review views from actual STL exports.')
