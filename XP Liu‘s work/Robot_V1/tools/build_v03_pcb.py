"""Create a v0.3 placement and routing seed from its exported native netlist.

Requires KiCad's bundled Python. The final native PCB is edited/imported separately.
This tool writes only temp/pcb-v03/seed.kicad_pcb, never the reviewed final board.
"""
from pathlib import Path
import json, math, xml.etree.ElementTree as ET
import pcbnew as k

ROOT=Path(__file__).resolve().parents[1]/'v0.3'
TMP=ROOT.parents[1]/'temp'/'pcb-v03'; TMP.mkdir(parents=True,exist_ok=True)
B=k.BOARD(); B.SetCopperLayerCount(2)
mm=k.FromMM
def pt(x,y):return k.VECTOR2I(mm(x+50),mm(y+50))
def delta(x,y):return k.VECTOR2I(mm(x),mm(y))
S=B.GetDesignSettings()
S.m_MinClearance=mm(.16);S.m_TrackMinWidth=mm(.16);S.m_CopperEdgeClearance=mm(.5)
S.m_ViasMinSize=mm(.6);S.m_MinThroughDrill=mm(.3)
xml=ET.parse(ROOT/'review/Netlist.xml');nets={};pinmap={}
for n in xml.findall('./nets/net'):
    name=n.get('name');v=k.NETINFO_ITEM(B,name);B.Add(v);nets[name]=v
    for p in n.findall('node'):pinmap[(p.get('ref'),p.get('pin'))]=name
pos={
 'U9':(32,7,0),'J21':(3,23,270),'U13':(10,23,0),'R33':(19,17,0),'R34':(19,19.5,0),
 'SW1':(11,12,0),'SW2':(11,46,0),'U12':(18,7,0),'C33':(18,11,90),
 'C29':(16,3,90),'C30':(20,3,90),'R29':(18,14,0),'R30':(44,22,0),
 'R31':(8,30.5,0),'R32':(12,30.5,0),'Q5':(9,34,0),'R35':(17,32,0),'R36':(14,35,0),'R37':(14,38,0),
 'J20':(4,35,0),'J22':(4,50,0),'JP1':(10,55,0),'C34':(15,59,0),'R44':(17,52,0),'R45':(17,55,0),
 'J14':(59,4,90),'J15':(77,4,90),'J17':(96,15,0),'J18':(96,35,0),'J8':(84,13,90),
 'Q1':(64,9,0),'R16':(59,9,0),'Q2':(81,9,0),'R17':(86,9,0),
 'Q3':(90,22,0),'R18':(87,25,0),'Q4':(90,52,0),'R19':(90,56,0),
 'U15':(63,18,0),'C36':(66,13,0),'U16':(58,31,0),'C37':(62,27,0),
 'U17':(72,28,0),'C38':(76,28,0),'U18':(49,30,0),'C39':(45,30,90),
 'R52':(69,24,0),'R53':(75,24,0),'R54':(49,35,0),'R55':(67,33,0),'R56':(67,36,0),
 'R1':(48,17,0),'R2':(48,20,0),
 'R57':(21,24,0),'R58':(80,28,0),'R59':(46,5,0),'R60':(51,5,0),'R61':(46,8,0),'R62':(51,8,0),'R63':(46,11,0),'R64':(51,11,0),
 'J12':(86,33,0),'J13':(86,45,0),'U5':(76,39,0),'C16':(80,34,0),
 'R11':(82,37,90),'R12':(82,41,90),'R13':(82,47,90),'R14':(82,51,90),
 'U4':(53,52,0),'U11':(46,52,0),'U10':(47,62,0),'C15':(56,49,90),'C32':(42,52,90),'C31':(43,61,90),
 'R38':(47,57,0),'R39':(52,61,90),'R40':(47,67,0),'R3':(40,45,0),'R9':(44,45,0),'R4':(51,46,0),'R10':(57,55,0),
 'J11':(60,43,0),'TP5':(60,51,0),
 'U14':(25,36,0),'C35':(29,31,0),'R46':(35,27,0),'R22':(17,40,0),'R23':(20,42,0),'C22':(20,46,90),'R47':(28,42,0),
 'R26':(25,50,0),'R48':(25,54,90),'R50':(29,54,90),'C25':(33,50,90),'D2':(33,54,0),
 'R27':(34,60,0),'R49':(34,64,90),'R51':(39,64,90),'C26':(39,60,90),'D3':(39,56,0),
 'R24':(29,67,90),'R25':(34,69,0),'C23':(38,69,0),
 'TP7':(44,26,0),'TP8':(43,35,0),'TP9':(54,37,0),'TP10':(23,31,0),'TP11':(36,45,0),'TP12':(40,49,0),
 'J1':(6,82,270),'J2':(6,66,270),'J3':(66,94,0),'J4':(41,94,0),'J19':(16,94,0),
 'D1':(18,67,90),'C1':(20,77,0),'C2':(24,69,90),'U1':(40,76,0),'C3':(36,76,90),'C4':(44,76,90),'C21':(49,76,90),
 'TP1':(24,84,0),'TP2':(60,74,0),'TP3':(37,82,0),'TP4':(45,82,0),'TP6':(30,80,0),
 'J9':(94,68,90),'J10':(94,88,90),
}
for u,y,rs,cs in [('U2',62,5,5),('U3',82,7,10)]:
    pos[u]=(77,y,0)
    for r,x,dy,rot in [(f'C{cs}',84,-4,90),(f'C{cs+1}',86,0,90),(f'C{cs+2}',84,3,90),(f'C{cs+3}',63,2,0),(f'C{cs+4}',65,-5,90),(f'R{rs}',70,1,90),(f'R{rs+1}',70,-4,0)]:pos[r]=(x,y+dy,rot)
for ref,x,y in [('R41',68,53),('R43',74,53),('R42',68,73),('R28',74,73)]:pos[ref]=(x,y,0)
fps={}
for c in xml.findall('./components/comp'):
    ref=c.get('ref');lib,name=c.findtext('footprint').split(':',1)
    assert lib=='Robot_V1';f=k.FootprintLoad(str(ROOT/'Robot_V1.pretty'),name);assert f,name
    B.Add(f);f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(k.LIB_ID(lib,name))
    x,y,rot=pos[ref];f.SetPosition(pt(x,y));f.SetOrientationDegrees(rot)
    stamp=c.find('tstamps').text.strip().split()[0]
    f.SetPath(k.KIID_PATH(c.find('sheetpath').get('tstamps')+stamp))
    if any(p.get('name')=='dnp' for p in c.findall('property')):f.SetAttributes(f.GetAttributes()|k.FP_DNP)
    f.Value().SetVisible(False);f.Reference().SetTextSize(delta(.8,.8));f.Reference().SetTextThickness(mm(.13))
    for pad in f.Pads():
        if (ref,pad.GetNumber()) in pinmap:pad.SetNet(nets[pinmap[(ref,pad.GetNumber())]])
    fps[ref]=f
assert set(pos)==set(fps),(set(pos)-set(fps),set(fps)-set(pos))
def line(a,b,layer=k.Edge_Cuts,width=.05):
    z=k.PCB_SHAPE();z.SetShape(k.SHAPE_T_SEGMENT);z.SetStart(pt(*a));z.SetEnd(pt(*b));z.SetLayer(layer);z.SetWidth(mm(width));B.Add(z)
for a,b in [((0,0),(100,0)),((100,0),(100,100)),((100,100),(0,100)),((0,100),(0,0))]:line(a,b)
def text(t,x,y,size=1,layer=k.F_SilkS):
    z=k.PCB_TEXT(B);z.SetText(t);z.SetPosition(pt(x,y));z.SetTextSize(delta(size,size));z.SetTextThickness(mm(.14));z.SetLayer(layer);B.Add(z);return z
base=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints')
for i,(x,y) in enumerate([(4,4),(96,4),(4,96),(96,96)],1):
    f=k.FootprintLoad(str(base/'MountingHole.pretty'),'MountingHole_3.2mm_M3');B.Add(f);f.SetReference('H'+str(i));f.SetPosition(pt(x,y));f.SetAttributes(f.GetAttributes()|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES|k.FP_BOARD_ONLY);f.Value().SetVisible(False);f.Reference().SetVisible(False)
text('ROBOT V1 v0.3 / TEAM 55',39,87,1.15)
text('DRAFT - DO NOT FABRICATE',42,89,.9)
text('RF CLEARANCE / NO METAL',32,-10,1,k.Dwgs_User)
text('100 x 100 mm / 2 layers / M3: 92 x 92 mm',50,104,1,k.Dwgs_User)
for t,x,y in [('UWB A',67,1.5),('UWB B',85,1.5),('TOF A',91,17),('TOF B',91,37),('MOTOR L',93,71),('MOTOR R',93,91),('6V I/O',74,90),('5V I/O',49,90),('3V3 I/O',24,90),('ESTOP NC',61,40),('CAM DNP',8,64),('DATA USB',8,26.5)]:text(t,x,y,.8)

def track_xy(net,coords,width=.25,layer=k.F_Cu):
    for a,b in zip(coords,coords[1:]):
        z=k.PCB_TRACK(B);z.SetStart(pt(*a));z.SetEnd(pt(*b));z.SetWidth(mm(width));z.SetLayer(layer);z.SetNet(nets[net]);B.Add(z)
def via(net,x,y):
    z=k.PCB_VIA(B);z.SetPosition(pt(x,y));z.SetWidth(mm(.65));z.SetDrill(mm(.3));z.SetViaType(k.VIATYPE_THROUGH);z.SetLayerPair(k.F_Cu,k.B_Cu);z.SetNet(nets[net]);B.Add(z)
# Solid EP necks lead to through vias outside all exposed solder lands.
for ref in ['U2','U3']:
    x,y,_=pos[ref]
    for dy in [-3.8,3.8]:
        track_xy('GND',[(x,y),(x,y+dy)],1.5)
        for dx in [-1,0,1]:via('GND',x+dx,y+dy)
        track_xy('GND',[(x-1,y+dy),(x+1,y+dy)],.65)
# ESP module EP has segmented paste, no via-in-pad; vias are under module body.
for x in [27.5,33.5]:
    track_xy('GND',[(30.5,9.46),(x,9.46)],.6);via('GND',x,9.46)
# Watchdog ground EP, via beyond the exposed pad but inside its assembly body.
track_xy('GND',[(47,62),(47,64.5)],.6);via('GND',47,64.5)

B.BuildConnectivity();B.SetFileName(str(TMP/'seed.kicad_pcb'))
k.SaveBoard(str(TMP/'seed.kicad_pcb'),B)
# KiCad net classes are carried by the project; set widths for bulk paths.
p=json.loads((ROOT/'Robot_V1.kicad_pro').read_text())
rules=p['board']['design_settings']['rules']
rules.update(min_clearance=.16,min_track_width=.16,min_through_hole_diameter=.3,min_via_diameter=.6,min_copper_edge_clearance=.5,min_hole_clearance=.16)
nc={'bus_width':12,'clearance':.16,'diff_pair_gap':.18,'diff_pair_via_gap':.25,'diff_pair_width':.25,'line_style':0,'microvia_diameter':.3,'microvia_drill':.1,'name':'Default','pcb_color':'rgba(0, 0, 0, 0.000)','schematic_color':'rgba(0, 0, 0, 0.000)','track_width':.25,'via_diameter':.65,'via_drill':.3,'wire_width':6}
p['net_settings']['classes']=[nc]
power=['BAT_FUSED','BAT_PROTECTED','BAT_SW','VMOTOR_6V','MOTOR_L_OUT1','MOTOR_L_OUT2','MOTOR_R_OUT1','MOTOR_R_OUT2']
# Actual net names are validated below and used by the DSN patcher.
for name,width in [('Power',1.2),('Supply',.6)]:p['net_settings']['classes'].append(dict(nc,name=name,track_width=width))
p['net_settings']['netclass_patterns']=[{'netclass':'Power','pattern':n} for n in nets if n in power or n.startswith('MOTOR_') and ('OUT' in n or n.endswith(('_A','_B')))]+[{'netclass':'Supply','pattern':n} for n in ['+3V3_MCU','+3V3_PER','+5V_SYS','+5V_CAM']]
(TMP/'seed.kicad_pro').write_text(json.dumps(p,indent=2)+'\n')
print(json.dumps({'footprints':len(fps),'nets':len(nets),'outline':[100,100],'seed':str(TMP/'seed.kicad_pcb'),'motor_nets':[n for n in nets if 'MOTOR' in n]},indent=2))
