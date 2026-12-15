"""M10 review drawing. Geometry in M08 world coordinates, dimensions in mm."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patches, font_manager
from matplotlib.collections import PolyCollection
import trimesh

OUT = Path(__file__).resolve().parent
M08 = OUT.parent / "minimal_chassis_v8"
poses = {r["name"]: r["native_world_bounds_mm"] for r in
         json.loads((M08 / "exported_occurrence_poses.json").read_text())}
for file in ("msyh.ttc", "msyhbd.ttc"):
    font_manager.fontManager.addfont(str(Path("C:/Windows/Fonts") / file))
plt.rcParams.update({"font.family": "Microsoft YaHei", "axes.unicode_minus": False})
ink = "#203746"
fig = plt.figure(figsize=(14, 9), facecolor="#f8f8f4")
fig.text(.047,.94,"M10  /  紧凑底盘布局评审",fontsize=25,color=ink,weight="bold")
fig.text(.047,.901,"俯视按比例  ·  车头朝上  ·  尺寸 mm  ·  原点沿用 M08 装配坐标",fontsize=12,color=ink)
a = fig.add_axes([.037,.068,.54,.79])
a.set(xlim=(-7,275),ylim=(324,23),aspect="equal")
a.axis("off")
def rect(ax,x,y,w,h,c,ec=None,**kw):
    ax.add_patch(patches.Rectangle((x,y),w,h,facecolor=c,edgecolor=ec or c,lw=1,**kw))
def label(ax,x,y,t,size=8,**kw):
    ax.text(x,y,t,ha="center",va="center",fontsize=size,color=ink,**kw)
def region(name,c,hatch=None,dx=0,dy=0,outline=False):
    (x,y,_),(X,Y,_) = poses[name]
    rect(a,x+dx,y+dy,X-x,Y-y,"none" if outline else c,c,hatch=hatch)
def dimension(ax,p,q,s,off=(0,0),rotation=0):
    ax.annotate("",q,p,arrowprops={"arrowstyle":"<->","color":ink,"lw":1})
    label(ax,(p[0]+q[0])/2+off[0],(p[1]+q[1])/2+off[1],s,9,rotation=rotation,
          bbox=dict(facecolor="#f8f8f4",edgecolor="none",pad=1))
poly=[(53,42),(201,42),(243,88),(243,305),(11,305),(11,88)]
a.add_patch(patches.Polygon(poly,facecolor="#e4eded",edgecolor="#23656b",lw=2))
a.plot([127,127],[42,305],ls=":",lw=.8,color="#75898c")
dimension(a,(11,315),(243,315),"232")
dimension(a,(1,42),(1,305),"263",rotation=90)
dimension(a,(53,34),(201,34),"车鼻 148")
for component in ["REF_TOF_5396_-32.8","REF_TOF_5396_32.8","REF_CAMERA_front_outline"]:
    region(component,"#a85d31",dy=37)
for name in ("REF_CLEAR_TOF_right_headers","REF_CLEAR_TOF_left_headers","REF_CLEAR_CAM_front_headers"):
    region(name,"#b58947",hatch="//",dy=37,outline=True)
for x,t in [(94.2,"ToF"),(127,"CAM"),(159.8,"ToF")]:label(a,x,55,t,8)
label(a,127,74,"排针之后另留 11.7 至座外缘",7)
rect(a,80.7,81.2,92.6,57.6,"#d6bdd6","#795f7d")
rect(a,84.9,88.5,83.6,43,"#eadbea","#795f7d")
for x in (104,150):
    a.plot([x,x],[82.5,137.5],lw=1.5,ls="--",color="#8e688f")
label(a,127,103,"电池横置",11)
label(a,127,112,"83.8 × 43.5 内腔",7.5)
label(a,127,124,"中心 (127, 110)",7)
a.annotate("",(78,95),(81,110),arrowprops=dict(arrowstyle="->",color="#78547c",connectionstyle="arc3,rad=-.4"))
for s in [-1,1]:
    dx=s*9; cx=127+s*69
    region(f"REF_WHEEL_{s}_D65_W25_hub_offset_provisional","#657781",dx=dx)
    mesh=trimesh.load_mesh(M08/"reference_stl"/f"REF_FIT0450_OFFICIAL_{s}.stl")
    tri=mesh.triangles[:,:,:2].copy(); tri[:,:,0]+=dx
    a.add_collection(PolyCollection(tri,facecolor="#ad8c65",edgecolor="none"))
    rect(a,cx-12.5,110.8,25,41.7,"none","#8b581c")
    for y in [117,142]:
        rect(a,cx-10.8,y-2.2,21.6,4.4,"#c67e36")
    region("REF_CLEAR_MOTOR_PLUG_"+("right" if s==-1 else "left"),"#987a56",dx=dx,outline=True,hatch="..")
    label(a,127+s*95,141,"Ø65",7,rotation=90)
    a.plot(127+s*95,124,"o",ms=5,color="white")
    a.plot([127+s*95,127],[124,260],":",lw=.7,color="#697a82")
a.plot([32,222],[124,124],":",lw=.7,color="#697a82")
region("REF_CLEAR_ESP32_ANTENNA","#a75d77",outline=True,hatch="//")
label(a,158,149,"ESP 天线预留",7)
rect(a,57,159,140,120,"#ccdfd7","#648b7f",alpha=.75)
label(a,127,177,"主板  140 × 120",10)
rect(a,88.8,186,79.2,48,"#e5caa5","#9e7b53")
rect(a,92,190.5,70,39,"none","#9e7b53")
label(a,127,207,"DFR0946",10)
label(a,127,217,"板下 / 金属底 70 × 39",7)
region("REF_CLEAR_J21","#457ba4",hatch="//",outline=True)
label(a,225,168.8,"USB-C 侧窗",7.5)
for n in poses:
    if n.startswith("REF_CLEAR_TOOL_") or n in ("REF_CLEAR_J17","REF_CLEAR_J18","REF_CLEAR_J8"):
        region(n,"#728f80",outline=True,hatch="..")
region("03_CASTER_20mm_low_saddle","#718797",outline=True)
a.plot(127,260,"o",ms=5,color=ink)
label(a,127,251,"分体轮座",8)
for n in poses:
    if n.startswith("05_UWB"):region(n,"#7ca7ab")
    if n.startswith("REF_TAG_"):region(n,"#405565")
    if n.startswith("REF_UWB_") and n.endswith("carrier"):region(n,"#235963")
for x in [35,219]:label(a,x,268,"UWB",7.5,rotation=90)
region("REF_CLEAR_CAM_rear_headers","#b58947",outline=True,hatch="//")
region("REF_CAMERA_rear_outline","#a85d31")
label(a,127,291,"后 CAM",7)
# Two distinct cable paths, intentionally schematic and outside the RF patch.
for xs,ys,col in [([81,77,80,80,88],[110,101,104,143,158],"#a76732"),
                  ([160,174,173,173,179],[66,77,91,134,137],"#3c8a91")]:
    a.plot(xs,ys,dashes=(2,2),lw=1.25,color=col)
fig.text(.595,.835,"横向空间给扎带和轮胎",fontsize=16,color=ink,weight="bold")
fig.text(.595,.784,"轮距 172 → 190，轮胎外宽 215。\n每侧座外缘至电池框 10.2，胎外缘至壳外线 8.5。\n壳厚试取 2.4，直侧壁至名义轮胎还剩 6.1。",fontsize=11,color=ink,linespacing=1.55,va="top")
fig.text(.595,.603,"侧视高度链",fontsize=16,color=ink,weight="bold")
side=fig.add_axes([.60,.397,.36,.165]);side.set(xlim=(36,310),ylim=(-22,98),aspect="auto");side.axis("off")
side.plot([42,305],[-13.85,-13.85],color="#7f8585",lw=1)
rect(side,42,0,263,3,"#69898a")
rect(side,88.5,5.4,43,71,"#d6bdd6")
rect(side,190.5,5.4,39,32,"#d3b58c")
rect(side,159,52,120,1.51,"#538675")
side.add_patch(patches.Ellipse((124,18.65),65,65,fill=False,ls="--",ec="#71838d"))
side.plot([248,272],[6.15,6.15],lw=2,color=ink)
side.plot([260,260],[-13.85,6.15],lw=2,color=ink)
label(side,106,87,"电池 Z76.4",7.5)
label(side,213,73,"主板底 Z52",8)
label(side,204,21,"DC",7.5)
label(side,273,27,"支撑轮 H20",8)
label(side,180,-8,"底盘底 Z0",7.5)
fig.text(.595,.35,"装配时留出的空间",fontsize=16,color=ink,weight="bold")
fig.text(.595,.311,"•  车鼻三块板保留后插 20，线束向两侧折回。\n•  USB-C 区通到壳外；排针、端子从上方操作。\n•  后摄排针顶 Z49，主板底 Z52，名义仅差 3。\n•  四块 Tag 统一为 50 黑框 / 68.5 载板。",fontsize=10.5,color=ink,linespacing=1.6,va="top")
fig.text(.048,.033,"金色条为电机扎带，斜线为插头或天线预留，点线三角为名义支承区。线束示意需用实物复核。",fontsize=9,color=ink)
fig.savefig(OUT/"M10_layout.png",dpi=150,facecolor=fig.get_facecolor())




