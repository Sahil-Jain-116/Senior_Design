from pathlib import Path
from docx import Document
from docx.shared import Pt
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle,FancyArrowPatch,Polygon
import shutil
r=Path(__file__).parent
path=r/'ECE445_Design_Document_2026-10-02.docx'
if not (r/'Before_official_check.docx').exists():shutil.copy2(path,r/'Before_official_check.docx')
d=Document(r/'Before_official_check.docx')
for p in d.paragraphs:
    if p.text.startswith('Coordinated mobile robots must'):
        p.add_run(' The expected improvement over our earlier per-robot-computer proposal is reduced duplicated computing hardware and easier shared logging by reusing phones and one computer. The engineering contribution is the integration of calibrated AprilTag observations [4], explicit stale-data handling, and independently tested local motor-disable circuits; we do not claim a new pose-estimation algorithm. This testbed makes communication and visibility failures measurable before attempting broader cooperative mapping.')
# Make the left-hand requirement independently measurable, retaining all detailed procedures.
requirements={
0:['P1 — HLR1/2: loaded mass ≤1.5 kg; approximately 200 × 200 mm chassis target; tag-size uncertainty ≤0.5 mm and mount shift ≤1 mm.','P2 — HLR2/3: measured wheel speed plus uncertainty shall not exceed 0.10 m/s.','P3 — HLR2: nominal swept-footprint clearance ≥0.10 m and visible leader tag along both routes.'],
2:['L1 — HLR1: each follower shall pass ≥8/10 static poses; each passing pose has ≥90% valid samples and 95th-percentile errors plus uncertainty ≤5 cm and ≤5°.','L2 — HLR2/3: ≥20 valid updates/s in every complete 1 s window; accepted capture-to-publication age ≤100 ms.','L3 — Final-position budget: tag-size uncertainty ≤0.5 mm; transform translation uncertainty ≤5 mm; held-out reprojection RMS ≤0.5 pixel.','L4 — HLR3: complete visual loss shall cause physical stopping plus timing uncertainty within 0.50 s.','L5 — HLR3: reject all 10 injections per invalid-data class; rejected data shall not renew the 150 ms visual freshness timer.'],
4:['C1 — HLR2/3: all 12 state-transition cases shall follow Section 2.4.2; faults take priority and reconnection alone never enables motion.','C2 — HLR3: each required-telemetry loss shall cause stopping plus uncertainty ≤0.50 s; 100 duplicate/reordered packets shall not renew freshness.','C3 — HLR3: all 100 injections per malformed/stale command class shall be rejected; command loss shall cause stopping plus uncertainty ≤0.50 s.','C4 — HLR2: at least 8/10 whole-system trials shall meet every following, final-pose, timing, and no-contact condition.'],
6:['E1 — HLR1–3: 6 V, 5 V and 3.3 V rails shall stay within ±5%, with ≤100 mV peak-to-peak ripple and no reset over specified load tests.','E2 — HLR2: after 0.5 s settling, absolute wheel-speed error ≤0.01 m/s for ≥95% of samples.','E3 — HLR3: command expiry shall disable drive within 0.11 s of the last valid lease; physical stop plus uncertainty ≤0.50 s.','E4 — HLR3: opening J11 shall drive both nSLEEP pins low within 10 ms, independently of PWM; physical stop plus uncertainty ≤0.50 s.','E5 — HLR3: bus ADC error ≤0.15 V; motor current regulation 1.2–1.8 A; BAT_SW <6.8 V for 100 ms shall latch a stop.','E6 — HLR2: accessible surfaces ≤50°C and measured case hotspots ≤70°C during specified thermal tests, with no reset or driver thermal fault.','E7 — HLR3: MCU reset shall disable drive, stop motion plus uncertainty within 0.50 s, and remain IDLE after reboot.'],
7:['V1 — HLR1–3: propagated reference uncertainty shall be ≤1 cm and ≤1°; timing alignment residual ≤0.02 s; reference trajectories shall not feed control.','V2 — HLR1–3: every synthetic scorer case shall match hand-calculated counts, durations and pass/fail results.']}
for ti,values in requirements.items():
    for row,text in zip(d.tables[ti].rows[1:],values):
        row.cells[0].text=text
        for p in row.cells[0].paragraphs:
            p.paragraph_format.space_after=Pt(4)
            for run in p.runs:run.font.size=Pt(9)
# Explicitly retain the TA discussion gate required by the official tolerance-analysis guidance.
for p in d.paragraphs:
    if p.text.startswith('The principal tolerance analysis'):
        p.add_run(' The team must review and confirm this critical-interface choice with the TA; this document does not claim that discussion has already occurred.')
fig,ax=plt.subplots(figsize=(10,6));ax.set(xlim=(0,10),ylim=(0,6));ax.axis('off')
ax.add_patch(Rectangle((.5,.45),6.15,5.0,facecolor='#f0f4f7',edgecolor='#6b7f8a',linestyle='--',linewidth=1.5))
ax.text(3.5,5.62,'Supervised 3 m x 3 m indoor test field',ha='center',fontsize=12)
def robot(x,y,label,col):
    ax.add_patch(Rectangle((x-.48,y-.42),.96,.84,facecolor=col,edgecolor='#24435a',linewidth=1.7))
    for xx in [x-.6,x+.47]:ax.add_patch(Rectangle((xx,y-.27),.13,.54,color='#34464f'))
    ax.add_patch(Rectangle((x-.17,y-.24),.34,.5,facecolor='#243b50',edgecolor='white'))
    ax.add_patch(Rectangle((x-.13,y-.19),.26,.38,facecolor='#bfdeed'))
    ax.text(x,y-.68,label,ha='center',fontsize=11)
    ax.add_patch(FancyArrowPatch((x,y+.5),(x,y+.95),arrowstyle='-|>',mutation_scale=14,color='#24435a'))
robot(3.5,3.8,'A: manual leader','#a9d3e4')
robot(2.05,1.65,'B: left follower','#d1e1bd');robot(4.9,1.65,'C: right follower','#d1e1bd')
ax.add_patch(Rectangle((3.22,3.32),.56,.18,facecolor='white',edgecolor='black'))
for k in [0,2,3]:ax.add_patch(Rectangle((3.24+k*.13,3.34),.1,.13,facecolor='black'))
ax.text(4.22,3.55,'AprilTag',fontsize=10)
for x in [2.05,4.9]:
    ax.add_patch(FancyArrowPatch((x,2.15),(3.5,3.3),arrowstyle='->',mutation_scale=12,linestyle='--',color='#638644'))
ax.text(3.5,.7,'Phones face the leader; followers keep separate offsets',ha='center',fontsize=9)
# Laptop and operator outside the field.
ax.add_patch(Rectangle((7.25,2.2),2.2,1.25,facecolor='#d9eaf3',edgecolor='#24435a',linewidth=2))
ax.add_patch(Polygon([[7.25,2.2],[9.45,2.2],[9.7,1.95],[7,1.95]],closed=True,facecolor='#b7cbd6',edgecolor='#24435a'))
ax.text(8.35,2.83,'Shared computer\nLive video + controls',ha='center',va='center',fontsize=10)
ax.add_patch(Circle((8.35,4.4),.22,facecolor='#e8c7aa',edgecolor='#34464f'))
ax.plot([8.35,8.35],[4.18,3.75],color='#34464f',linewidth=3)
ax.plot([7.95,8.35,8.75],[3.8,4.02,3.8],color='#34464f',linewidth=2)
ax.text(8.35,4.85,'Operator',ha='center',fontsize=11)
ax.annotate('Local Wi-Fi\nvideo / commands',xy=(6.1,2.8),xytext=(8.25,1.0),ha='center',fontsize=10,arrowprops={'arrowstyle':'<->','linestyle':':','color':'#246594'})
ax.add_patch(Rectangle((.85,4.65),.6,.35,facecolor='#637789'));ax.add_patch(Circle((1.15,4.82),.12,facecolor='#213342'))
ax.text(1.62,4.86,'Overhead reference camera\nScoring only',va='center',fontsize=9)
fig.savefig(r/'figure1_usage.png',dpi=220,bbox_inches='tight');plt.close(fig)
shape=d.inline_shapes[0];rid=shape._inline.graphic.graphicData.pic.blipFill.blip.embed
d.part.related_parts[rid]._blob=(r/'figure1_usage.png').read_bytes()
for i,row in enumerate(d.tables[9].rows):
    for c in row.cells:
        for p in c.paragraphs:p.paragraph_format.keep_with_next=i<len(d.tables[9].rows)-1
d.save(path)
print('Official audit edits saved')
