"""Render actual exported exterior strap-retaining grooves."""
from pathlib import Path
import trimesh,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
P=Path(__file__).parent
m=trimesh.load_mesh(P/'stl_assembly/04_PHONE_right_adjustable_tall_shoe.stl')
fig=plt.figure(figsize=(11,7),facecolor='#f6f8fb')
light=np.array([.3,.5,1]);light/=np.linalg.norm(light)
for k,(elev,azim,title) in enumerate([(20,115,'Rear / exterior strap grooves'),(20,155,'Outer side / lower retaining shoulders')],1):
    ax=fig.add_subplot(1,2,k,projection='3d');ax.set_facecolor('#f6f8fb')
    colors=np.tile(to_rgba('#62a6bc'),(len(m.faces),1));colors[:,:3]*=(.55+.45*np.abs(m.face_normals@light))[:,None]
    ax.add_collection3d(Poly3DCollection(m.triangles,facecolors=colors,edgecolors='none'))
    lo,hi=m.bounds
    ax.set_xlim(lo[0]-5,hi[0]+5);ax.set_ylim(lo[1]-5,hi[1]+5);ax.set_zlim(0,90)
    ax.set_box_aspect((hi[0]-lo[0]+10,hi[1]-lo[1]+10,90));ax.set_proj_type('ortho');ax.view_init(elev,azim);ax.set_axis_off();ax.set_title(title,fontsize=12)
fig.suptitle('M07B PHONE SHOE | actual native-export geometry',fontsize=19,fontweight='bold',color='#21384c')
fig.text(.08,.075,'Each shoe: two exterior grooves, 3 mm high x 1.2 mm deep; 2.8 mm wall remains.',fontsize=12)
fig.text(.08,.038,'Grooves wrap the rear and outer side. Lower shoulders hold the strap against downward sliding.',fontsize=10,color='#52697b')
plt.subplots_adjust(left=.02,right=.98,top=.87,bottom=.15,wspace=.05)
fig.savefig(P/'review_phone_horizontal_slots.png',dpi=160)
print('Rendered actual phone backrest detail.')
