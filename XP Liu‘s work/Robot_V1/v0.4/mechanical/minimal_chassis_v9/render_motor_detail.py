"""Render actual exported trial mesh and its longitudinal section."""
from pathlib import Path
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
P=Path(__file__).parent
m=trimesh.load_mesh(P/'fit_trials/M09_MOTOR_right_tie_fit.stl')
fig=plt.figure(figsize=(13,6),facecolor='#f6f8fb')
ax=fig.add_subplot(121,projection='3d',facecolor='#f6f8fb')
pc=Poly3DCollection(m.triangles,facecolor='#78abb5',edgecolor='#436371',linewidth=.15)
ax.add_collection3d(pc)
ax.set_xlim(0,28);ax.set_ylim(0,47);ax.set_zlim(0,22)
ax.set_box_aspect((28,47,22));ax.view_init(elev=27,azim=-53);ax.set_axis_off()
ax.set_title('Actual right motor trial mesh',fontsize=15,color='#21384c')
bx=fig.add_subplot(122,facecolor='#f6f8fb')
section=m.section(plane_origin=[15,0,0],plane_normal=[1,0,0])
for curve in section.discrete:
    bx.plot(curve[:,1],curve[:,2],color='#237d82',lw=2)
for y in [9,34]:
    bx.annotate('4.2 x 2 mm tunnel',xy=(y,4.4),xytext=(y,17),ha='center',fontsize=10,
                arrowprops=dict(arrowstyle='->',color='#91612d'),color='#805324')
bx.text(23.5,-3,'Continuous flat underside; 3.4 mm below tunnels',ha='center',fontsize=10,color='#263d50')
bx.set_xlim(-2,49);bx.set_ylim(-6,23);bx.set_aspect('equal')
bx.set_xlabel('Fore / aft position (mm)');bx.set_ylabel('Height (mm)')
bx.set_title('Longitudinal section through saddle',fontsize=15,color='#21384c')
bx.spines[['top','right']].set_visible(False)
fig.suptitle('M09 motor mount | rigid lower location + two zip ties',fontsize=19,color='#21384c',y=.98)
fig.text(.06,.07,'Ties pass across the saddle through these tunnels, then wrap over the motor. Tall snap hooks removed.',fontsize=11,color='#425b6e')
fig.text(.06,.025,'Fore / aft clear gap: 37.4 → 37.1 mm. Low side-wall clear gap: 19 mm. Physical fit remains to be tested.',fontsize=11,color='#425b6e')
fig.subplots_adjust(top=.86,bottom=.2,wspace=.15)
fig.savefig(P/'motor_mount_detail.png',dpi=150)
