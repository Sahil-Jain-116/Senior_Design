"""Place and prepare a four-layer v0.4 board. Writes v0.4 only.

Run using KiCad's bundled Python after exporting the v0.4 netlist.
The final router session is imported by finish_v04_pcb.py.
"""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

from pathlib import Path
import pcbnew as k
import json, xml.etree.ElementTree as ET, shutil
R=Path(__file__).resolve().parents[1]/'v0.4'
TMP=R.parents[1]/'tmp/v04-research';TMP.mkdir(parents=True,exist_ok=True)
mm=k.FromMM
def v(x,y):return k.VECTOR2I(mm(x),mm(y))
def p(x,y):return v(x+50,y+50)

# A wire-mount footprint is deliberately independent of undocumented module pad
# locations. The four 1.3mm plated holes take short flexible leads. The four
# 3.2mm NPTH holes secure an insulating cradle/strap, not vendor mounting holes.
mask=k.LSET(k.LSET.AllCuMask());mask.AddLayer(k.F_Mask);mask.AddLayer(k.B_Mask)
f=k.FOOTPRINT(None);f.SetFPID(k.LIB_ID('Robot_V1','Module_WireMount_30x26'));f.SetReference('PS');f.SetValue('BOARD-MOUNT MODULE')
for num,x,y in [('1',-12,-10),('2',-12,10),('3',12,-10),('4',12,10)]:
    a=k.PAD(f);a.SetNumber(num);a.SetPosition(v(x,y));a.SetSize(v(3,3));a.SetDrillSize(v(1.3,1.3));a.SetAttribute(k.PAD_ATTRIB_PTH);a.SetShape(k.PAD_SHAPE_CIRCLE);a.SetLayerSet(mask);f.Add(a)
for x in [-15,15]:
    for y in [-13,13]:
        a=k.PAD(f);a.SetPosition(v(x,y));a.SetSize(v(3.2,3.2));a.SetDrillSize(v(3.2,3.2));a.SetAttribute(k.PAD_ATTRIB_NPTH);a.SetShape(k.PAD_SHAPE_CIRCLE);a.SetLayerSet(mask);f.Add(a)
for layer,xy in [(k.F_Fab,(-11.5,-12,11.5,12)),(k.F_CrtYd,(-17,-15,17,15)),(k.F_SilkS,(-11,-12,11,12))]:
    a=k.PCB_SHAPE(f);a.SetShape(k.SHAPE_T_RECT);a.SetStart(v(xy[0],xy[1]));a.SetEnd(v(xy[2],xy[3]));a.SetLayer(layer);a.SetWidth(mm(.12 if layer==k.F_SilkS else .05));f.Add(a)
f.SetAttributes(k.FP_THROUGH_HOLE)
k.FootprintSave(str(R/'Robot_V1.pretty'),f)

B=k.BOARD();B.SetCopperLayerCount(4);B.SetFileName(str(R/'Robot_V1.kicad_pcb'))
S=B.GetDesignSettings();S.m_MinClearance=mm(.2);S.m_TrackMinWidth=mm(.2);S.m_CopperEdgeClearance=mm(.5);S.m_ViasMinSize=mm(.65);S.m_MinThroughDrill=mm(.3)
xml=ET.parse(R/'review/Netlist.xml');nets={};pinmap={}
for n in xml.findall('./nets/net'):
    name=n.get('name');a=k.NETINFO_ITEM(B,name);B.Add(a);nets[name]=a
    for node in n.findall('node'):pinmap[node.get('ref'),node.get('pin')]=name
pos={
 'U9':(32,7,0),'J21':(3,23,270),'U13':(10,23,0),'R33':(19,17,0),'R34':(19,19.5,0),
 'SW1':(9,12,0),'SW2':(52,8,0),'U12':(17,11,0),'C33':(17,14,0),'C29':(18,3,0),'C30':(18,6.5,0),
 'R29':(23,27,0),'R30':(37,27,0),'J20':(4,40,0),'R31':(8,30,0),'R32':(8,33,0),
 'Q5':(9,36,0),'R35':(11,30,0),'R36':(14,36,0),'R37':(11,41,0),
 'U14':(35,45,0),'C35':(35,39,0),'R22':(24,45,0),'R65':(24,49,0),'R23':(24,53,0),'C22':(30,53,90),
 'R47':(40,50,0),'R46':(27,34,0),'R64':(42,42,0),
 'J14':(60,5,90),'J15':(115,5,90),'Q1':(68,14,0),'R16':(58,20,0),'Q2':(122,14,0),'R17':(112,20,0),
 'C21':(80,9,0),'J17':(75,30,90),'J18':(115,30,90),'Q3':(80,38,0),'R18':(68,43,0),'Q4':(124,38,0),'R19':(112,43,0),
 'R1':(91,20,0),'R2':(91,24,0),'J8':(97,8,90),
 'J12':(4,58,0),'J13':(136,48,0),'U5':(80,53,0),'C16':(85,48,0),
 'R11':(10,48,0),'R12':(10,53,0),'R13':(118,48,0),'R14':(118,53,0),
 'J22':(53,40,0),'JP1':(51,62,0),'C34':(53,56,0),'U15':(63,54,0),'C36':(68,49,0),'R66':(68,59,0),
 'J23':(91,40,0),'JP2':(91,64,0),'C40':(91,58,0),'U16':(99,54,0),'C37':(104,49,0),'R67':(104,59,0),
 'JP3':(45,50,0),'U18':(75,68,0),'C39':(81,68,0),'R3':(53,71,0),'R10':(64,75,0),
 'J1':(12,112,0),'J2':(27,112,0),'J3':(42,112,0),'D1':(23,98,90),'C1':(40,98,0),'C2':(39,91,0),
 'PS1':(79,101,0),'PS2':(115.5,103,0),
 'J9':(6,81,270),'J10':(137,76,90),
 'TP1':(34,104,0),'TP2':(135,88,0),'TP3':(93,76,0),'TP7':(57,31,0),'TP6':(45,86,0),'TP5':(80,75,0),'TP8':(38,33,0),'TP10':(30,58,0),
}
for i,u in enumerate(['U2','U3']):
    x=20 if i==0 else 120;y=70;cs=5+i*5;rs=5+i*2
    pos[u]=(x,y,0)
    for ref,dx,dy,rot in [(f'C{cs}',7,-4,90),(f'C{cs+1}',10.5,0,90),(f'C{cs+2}',7,5,90),(f'C{cs+3}',15,7,0),(f'C{cs+4}',-7,5,90),(f'R{rs}',-7,0,90),(f'R{rs+1}',-11,-10,0)]:pos[ref]=(x+dx,y+dy,rot)
    pos['R41' if i==0 else 'R42']=(x-10,y+16,0)
    pos['R43' if i==0 else 'R28']=(x+3,y+16,0)
pos.update({'C13':(118,81,0),'R41':(17,87,0),'R43':(31,87,0),'R8':(110,58,0),'R28':(110,63,0),'R42':(99,68,0)})
fps={}
for c in xml.findall('./components/comp'):
    ref=c.get('ref');lib,name=c.findtext('footprint').split(':',1)
    f=k.FootprintLoad(str(R/'Robot_V1.pretty'),name);assert f,(ref,name)
    B.Add(f);f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(k.LIB_ID(lib,name))
    x,y,rot=pos[ref];f.SetPosition(p(x,y));f.SetOrientationDegrees(rot)
    stamp=c.findtext('tstamps').strip().split()[0];f.SetPath(k.KIID_PATH(c.find('sheetpath').get('tstamps')+stamp))
    if any(z.get('name')=='dnp' for z in c.findall('property')):f.SetAttributes(f.GetAttributes()|k.FP_DNP)
    f.Value().SetVisible(False);f.Reference().SetTextSize(v(.9,.9));f.Reference().SetTextThickness(mm(.14))
    for pad in f.Pads():
        n=pinmap.get((ref,pad.GetNumber()))
        if n:pad.SetNet(nets[n])
    fps[ref]=f
assert set(pos)==set(fps),(set(pos)-set(fps),set(fps)-set(pos))

def line(a,b,layer=k.Edge_Cuts,width=.05):
    z=k.PCB_SHAPE();z.SetShape(k.SHAPE_T_SEGMENT);z.SetStart(p(*a));z.SetEnd(p(*b));z.SetLayer(layer);z.SetWidth(mm(width));B.Add(z)
for a,b in [((0,0),(140,0)),((140,0),(140,120)),((140,120),(0,120)),((0,120),(0,0))]:line(a,b)
for i,(x,y) in enumerate([(4,4),(136,4),(4,116),(136,116)],1):
    f=k.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/MountingHole.pretty','MountingHole_3.2mm_M3');B.Add(f);f.SetReference('H'+str(i));f.SetPosition(p(x,y));f.SetAttributes(f.GetAttributes()|k.FP_BOARD_ONLY|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES);f.Value().SetVisible(False);f.Reference().SetVisible(False)
def text(t,x,y,size=1,layer=k.F_SilkS):
    a=k.PCB_TEXT(B);a.SetText(t);a.SetPosition(p(x,y));a.SetTextSize(v(size,size));a.SetTextThickness(mm(.15));a.SetLayer(layer);B.Add(a)
text('ROBOT V1 v0.4 / TEAM 55',74,119,1)
text('FRONT / KEEP ANTENNA CLEAR',33,-14,1,k.Dwgs_User)
text('140 x 120 mm / 4 layers / M3 hole pattern 132 x 112 mm',70,125,1,k.Dwgs_User)
for t,x,y in [('3V3 MODULE',76,101),('5V MODULE',113,101),('INSULATED CRADLE',76,105),('INSULATED CRADLE',113,105),('UWB L',67,2),('UWB R',122,2),('ToF L',83,27),('ToF R',123,27),('CAM A',55,36),('CAM B DNP',95,36),('UART A/B',46,47),('RESET',8,17),('BOOT',52,13),('BAT IN',14,107),('SWITCH',29,107),('EXT 6V',49,107),('MOTOR L',7,76),('MOTOR R',132,76)]:text(t,x,y,.85)

def track(net,pts,width=.25,layer=k.F_Cu):
    for a,b in zip(pts,pts[1:]):
        z=k.PCB_TRACK(B);z.SetStart(p(*a));z.SetEnd(p(*b));z.SetWidth(mm(width));z.SetLayer(layer);z.SetNet(nets[net]);B.Add(z)
def via(net,x,y):
    z=k.PCB_VIA(B);z.SetPosition(p(x,y));z.SetWidth(mm(.7));z.SetDrill(mm(.3));z.SetViaType(k.VIATYPE_THROUGH);z.SetLayerPair(k.F_Cu,k.B_Cu);z.SetNet(nets[net]);B.Add(z)
for r in ['U2','U3']:
    x,y,_=pos[r]
    for dy in [-4.2,4.2]:
        track('GND',[(x,y),(x,y+dy)],1.5)
        track('GND',[(x-1,y+dy),(x+1,y+dy)],.7)
        for dx in [-1,0,1]:via('GND',x+dx,y+dy)
for x in [27.5,33.5]:
    track('GND',[(30.5,9.46),(x,9.46)],.6);via('GND',x,9.46)
# Preserve the reviewed USB copper geometry with identical component placement.
old=k.LoadBoard(str(R.parent/'v0.3/Robot_V1.kicad_pcb'))
for t in old.GetTracks():
    if t.GetNetname() in ['USB_DM_PORT','USB_DP_PORT','USB_DM_MCU','USB_DP_MCU']:
        z=t.Duplicate();z.SetNet(nets[t.GetNetname()]);B.Add(z)

B.BuildConnectivity();k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),B)
proj=json.loads((R/'Robot_V1.kicad_pro').read_text());rules=proj['board']['design_settings']['rules']
rules.update(min_clearance=.16,min_track_width=.16,min_through_hole_diameter=.3,min_via_diameter=.65,min_copper_edge_clearance=.5,min_hole_clearance=.16)
nc={'bus_width':12,'clearance':.2,'diff_pair_gap':.18,'diff_pair_via_gap':.25,'diff_pair_width':.25,'line_style':0,'microvia_diameter':.3,'microvia_drill':.1,'name':'Default','pcb_color':'rgba(0, 0, 0, 0.000)','schematic_color':'rgba(0, 0, 0, 0.000)','track_width':.25,'via_diameter':.7,'via_drill':.3,'wire_width':6}
proj['net_settings']['classes']=[nc,dict(nc,name='Power',track_width=1.5,via_diameter=.9,via_drill=.4),dict(nc,name='Supply',track_width=.7,via_diameter=.8,via_drill=.4),dict(nc,name='USB',clearance=.16,track_width=.2)]
power=['BAT_FUSED','BAT_PROTECTED','BAT_SW','VMOTOR_6V','MOTOR_L_OUT1','MOTOR_L_OUT2','MOTOR_R_OUT1','MOTOR_R_OUT2']
proj['net_settings']['netclass_patterns']=[{'netclass':'Power','pattern':n} for n in power]+[{'netclass':'Supply','pattern':n} for n in ['+3V3','+5V_SYS','+5V_CAM','+5V_CAM_B']]+[{'netclass':'USB','pattern':'USB_D*'}]
proj['board']['design_settings']['drc_exclusions']=[]
(R/'Robot_V1.kicad_pro').write_text(json.dumps(proj,indent=2)+'\n')
(R/'Robot_V1.kicad_dru').write_text('(version 1)\n(rule "USB fine-pitch local clearance" (condition "A.NetName == \'USB_DM_PORT\' || A.NetName == \'USB_DP_PORT\' || B.NetName == \'USB_DM_PORT\' || B.NetName == \'USB_DP_PORT\'") (constraint clearance (min 0.16mm)))\n')
# Reload project net classes before export.
B=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'))
assert k.ExportSpecctraDSN(B,str(TMP/'v04.dsn'))
# Assign explicit routing widths; the standalone pcbnew exporter does not
# automatically bind project net classes in this installation.
from build_schematic import psex,sx,one,children,Atom
raw=(TMP/'v04.dsn').read_text().replace('\\','/').replace('(string_quote ")','(string_quote "\\\"")')
dsn=psex(raw);network=one(dsn,'network');cl=children(network,'class')[0]
allnames=[x for x in cl[2:] if not isinstance(x,list)]
network.remove(cl)
for label,ns,width in [('Power',power,1500),('Supply',['+3V3','+5V_SYS','+5V_CAM','+5V_CAM_B'],700),('Default',[n for n in allnames if n not in power+['+3V3','+5V_SYS','+5V_CAM','+5V_CAM_B']],250)]:
    network.append([Atom('class'),label,*ns,[Atom('circuit'),[Atom('use_via'),'Via[0-3]_700:300_um']],[Atom('rule'),[Atom('width'),Atom(str(width))],[Atom('clearance'),Atom('200')]]])
structure=one(dsn,'structure')
structure.append(psex('(autoroute_settings (fanout off) (autoroute on) (postroute on) (vias on) (layer_rule In1.Cu (active off)) (layer_rule In2.Cu (active on)))'))
library=one(dsn,'library')
empty={a[1] for a in children(library,'padstack') if not children(a,'shape')}
for a in list(library):
    if isinstance(a,list) and a[0]=='padstack' and a[1] in empty:library.remove(a)
for a in children(library,'image'):
    a[:]=[z for z in a if not (isinstance(z,list) and z[0]=='pin' and z[1] in empty)]
(TMP/'v04.dsn').write_text(sx(dsn).replace('(string_quote "\\\"")','(string_quote ")'))
(R/'review/Placement.json').write_text(json.dumps(pos,indent=2))
print('Placed',len(fps),'components; exported',TMP/'v04.dsn')
