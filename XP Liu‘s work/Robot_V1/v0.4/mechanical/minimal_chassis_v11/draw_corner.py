"""Section through the actual shared slides at Z28, with a rear width chain."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon
from matplotlib import font_manager
import cadquery as cq
import trimesh
d=Path(__file__).parent/"vehicle"
s=cq.importers.importStep(str(d/"01_M11_chassis.step")).val()
v,f=s.tessellate(.025,.1);m=trimesh.Trimesh([p.toTuple() for p in v],f)
paths=m.section(plane_normal=[0,0,1],plane_origin=[0,0,28.01]).discrete
cards=json.loads((d/"card_bounds.json").read_text())
font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"]="Microsoft YaHei"
fig,(a,b)=plt.subplots(1,2,figsize=(13,5),gridspec_kw={"width_ratios":[1.6,1]})
for ax in (a,b):
    for path in paths:
        if path[:,1].max()>200:ax.add_patch(Polygon(path[:,:2],facecolor="#376270",edgecolor="#203c49",lw=.5))
    for lo,hi in cards.values():
        ax.add_patch(Rectangle(lo[:2],hi[0]-lo[0],hi[1]-lo[1],fc="#e7ac56",ec="#9c6125",lw=.9))
    ax.set_aspect("equal");ax.axis("off")
def dim(ax,x1,x2,y,t):
    ax.annotate("",(x2,y),(x1,y),arrowprops=dict(arrowstyle="<->",color="#28404d",lw=1.1))
    ax.text((x1+x2)/2,y+2,t,ha="center",va="bottom",fontsize=10,color="#28404d")
a.set_xlim(4,250);a.set_ylim(258,349);dim(a,11,243,334,"车宽 232 mm")
dim(a,108,146,315,"槽架间 38")
a.add_patch(Rectangle((111,296),32,6,fc="#a4c2aa",ec="#42765f"))
a.annotate("后摄座 32 mm",xy=(127,298),xytext=(127,277),ha="center",arrowprops=dict(arrowstyle="->"))
a.text(60.875,290,"87.25 mm 载板",ha="center",fontsize=11)
a.text(193.125,290,"87.25 mm 载板",ha="center",fontsize=11)
a.set_title("后壁俯视  /  保留中央后摄",loc="left",fontsize=15)
b.set_xlim(7,41);b.set_ylim(280,312)
b.set_title("后角放大  /  离底盘 28 mm 截面",loc="left",fontsize=15)
b.annotate("2.70 mm 实体隔壁",xy=(16.4,297.1),xytext=(24,287.6),fontsize=10,arrowprops=dict(arrowstyle="->"))
b.text(32.1,303.5,"后 Tag",ha="center",fontsize=10);b.text(11.6,282,"侧 Tag",rotation=90,ha="right",fontsize=10)
fig.text(.08,.075,"蓝色为底盘柱截面，橙色为 3.2 mm 载板。两条独立槽各宽 3.4 mm，板从上方装入。",fontsize=11)
fig.subplots_adjust(left=.045,right=.98,top=.88,bottom=.17,wspace=.12)
fig.savefig(d/"M11_corner_dimensions.png",dpi=145)

