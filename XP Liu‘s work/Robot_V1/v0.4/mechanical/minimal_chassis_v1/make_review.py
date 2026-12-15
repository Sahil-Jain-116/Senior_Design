"""Generate engineering review drawings and audit unchanged printed tag meshes."""
from pathlib import Path
import hashlib, json
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon

OUT=Path(__file__).parent
OLD=OUT.parent/'vehicle_r10'
baseline=json.loads((OLD/'tag_geometry_baseline.json').read_text())['sha256']
checks=[]
for name, expected in baseline.items():
    data=(OLD/'stl'/name).read_bytes()
    mesh=trimesh.load_mesh(OLD/'stl'/name)
    actual=hashlib.sha256(np.round(mesh.vertices,6).astype('<f8').tobytes()+mesh.faces.astype('<i8').tobytes()).hexdigest()
    checks.append({'file':name,'expected':expected,'actual_canonical_mesh':actual,'file_sha256':hashlib.sha256(data).hexdigest(),'pass':actual==expected})
(OUT/'tag_preservation_audit.json').write_text(json.dumps({'count':len(checks),'all_pass':all(x['pass'] for x in checks),'files':checks},indent=2))

fig,(ax,side)=plt.subplots(1,2,figsize=(16,10),gridspec_kw={'width_ratios':[1.05,1]})
fig.patch.set_facecolor('#f7f9fc')
colors={'base':'#e5eaf0','pcb':'#9bd7bc','power':'#f8d383','phone':'#b6c9f1','sensor':'#c6b5e8','wheel':'#64748b'}
def box(x,y,w,h,label,color,axis=ax):
    axis.add_patch(Rectangle((x,y),w,h,fc=color,ec='#334155',lw=1.2))
    if label:axis.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=8)
def dim(axis,a,b,label,offset=(0,0)):
    axis.annotate('',b,a,arrowprops={'arrowstyle':'<->','color':'#243b53','lw':1})
    axis.text((a[0]+b[0])/2+offset[0],(a[1]+b[1])/2+offset[1],label,ha='center',va='center',fontsize=9,bbox={'fc':'white','ec':'none','pad':1})
box(-127,-145,254,305,'',colors['base'])
for sign in [-1,1]:
    box(sign*112-12.5,-105.5,25,65,'D65\nW25',colors['wheel'])
    box(sign*86-9.3,-89.2,18.6,75.35,'FIT0450\nofficial CAD',colors['power'])
    box(sign*99-16,73,32,8,'UWB',colors['sensor'])
    ax.plot([sign*61,sign*61],[-117,22],color='#c2410c',lw=2,ls='--')
box(-70,28,140,120,'Main PCB 140 x 120\nBottom Z18 / t1.6\nPopulated envelope HOLD',colors['pcb'])
for x in [-66,66]:
    for y in [32,144]:ax.add_patch(Circle((x,y),1.6,fc='white',ec='black'))
box(-53,-66,43,84,'Battery\nplate\n43 x 84\nTop Z74',colors['power'])
box(16,-59,39,70,'DFR0946\n39 x 70\nnominal',colors['power'])
box(-82.5,-112,165,12,'Phone seat 165 x 12 provisional',colors['phone'])
for x,label in [(-32.8,'ToF'),(0,'CAM'),(32.8,'ToF')]:
    box(x-12,-143,24,5,'',colors['sensor'])
    ax.text(x,-132,label,fontsize=7,ha='center')
box(-13.5,152,27,5,'',colors['sensor'])
ax.text(0,146,'Rear CAM provision',fontsize=7,ha='center')
ax.add_patch(Circle((0,135),10,fill=False,ls='--',ec='#475569'))
ax.text(0,118,'Caster (under PCB)',fontsize=8,ha='center')
ax.add_patch(Polygon([(-112,-73),(112,-73),(0,135)],fill=False,ec='#b91c1c',lw=1.5,ls='--'))
ax.plot([0,0],[-60,23],ls='--',color='#c2410c',lw=2)
ax.text(3,-17,'26 mm\nwire lane',ha='center',fontsize=8)
dim(ax,(-127,-165),(127,-165),'254 mm')
dim(ax,(-145,-145),(-145,160),'305 mm',(-15,0))
dim(ax,(-112,-73),(112,-73),'224 target track / hub fit HOLD',(0,-5))
ax.annotate('FRONT',xy=(0,-180),xytext=(0,-193),ha='center',arrowprops={'arrowstyle':'->'})
ax.set(xlim=(-180,155),ylim=(182,-205),aspect='equal',xlabel='X (mm), + vehicle left',ylabel='Y (mm), + rear')
ax.set_title('TOP / dimensioned packaging proposal',loc='left',weight='bold')
ax.grid(alpha=.15)

H=13.85
box(-145,H,305,3,'',colors['base'],side)
side.add_patch(Circle((-73,32.5),32.5,fill=False,ec='#334155',lw=2))
side.add_patch(Circle((135,7.5),7.5,fill=False,ec='#334155',lw=1))
side.plot([-175,180],[0,0],color='#334155',lw=2)
box(-112,H+6,12,74.29,'',colors['phone'],side)
box(-66,H+3,84,71,'Battery',colors['power'],side)
box(28,H+18,120,1.6,'',colors['pcb'],side)
box(74,H+90,6,50.5,'',colors['sensor'],side)
side.text(91,148,'UWB antenna\nZ130..140.5\n+ H13.85 nominal',fontsize=8)
box(-153,2,2.4,68.5,'', '#cbd5e1',side)
box(164,H+2,2.4,106,'','#cbd5e1',side)
side.annotate('Phone inserts upward\nActual lens path HOLD',xy=(-106,104),xytext=(-153,151),fontsize=9,arrowprops={'arrowstyle':'->'})
side.annotate('Front optical row\nGround height 45 target',xy=(-140,45),xytext=(-176,115),fontsize=9,arrowprops={'arrowstyle':'->'})
side.annotate('PCB bottom Z18\nCaster roof top Z13.15',xy=(60,H+18),xytext=(20,64),fontsize=8,arrowprops={'arrowstyle':'->'})
dim(side,(-73,-10),(135,-10),'208 wheel-to-caster')
side.text(-170,-27,'H = 32.5 - 11.15 - 7.5 = 13.85 mm (vendor nominal)\nOther side: 32.5 - 11.35 - 7.3 = same ground plane.',fontsize=9)
side.text(-170,-52,'Revised split interfaces: motor trays x2, caster saddle x1, phone jaws x2.\nBase x1, UWB posts x2, passive frame x1 target; optional solid shims.',fontsize=9)
side.set(xlim=(-185,190),ylim=(-65,180),aspect='equal',xlabel='Y (mm), + rear',ylabel='Height above ground (mm)')
side.set_title('SIDE / contact and service paths',loc='left',weight='bold')
side.grid(alpha=.15)
fig.suptitle('M01B CLEAN CHASSIS | VENDOR MOTOR UPDATE | INTERFACE REVIEW',x=.06,ha='left',fontsize=17,weight='bold')
fig.text(.06,.025,'Hardware sizes marked confirmed in DESIGN_REVIEW.txt. Placements, clearances, ground height and sensor extrinsics remain provisional.',fontsize=10)
fig.tight_layout(rect=(.02,.08,.99,.94))
fig.savefig(OUT/'dimensioned_layout.png',dpi=160)
fig.savefig(OUT/'dimensioned_layout.svg')
print(json.dumps({'tag_count':len(checks),'all_tags_unchanged':all(x['pass'] for x in checks),'layout':str(OUT/'dimensioned_layout.png')}))
