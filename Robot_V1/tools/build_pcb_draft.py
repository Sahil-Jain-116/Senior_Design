"""Build review-only placement PCB from exported KiCad netlist. Never run over manual edits."""
from pathlib import Path
import sys,json,csv,math
import pcbnew as k
from build_schematic import psex,children,one
R=Path(__file__).resolve().parents[1]
B=k.BOARD();B.SetCopperLayerCount(2)
mm=k.FromMM
def pt(x,y):return k.VECTOR2I(mm(x),mm(y))
S=B.GetDesignSettings();S.m_MinClearance=mm(.15);S.m_TrackMinWidth=mm(.2);S.m_CopperEdgeClearance=mm(.5);S.m_ViasMinSize=mm(.6);S.m_MinThroughDrill=mm(.2)
netlist=psex((R/'review/Robot_V1.net').read_text(encoding='utf-8'));nets={};pinmap={}
for n in children(one(netlist,'nets'),'net'):
 name=one(n,'name')[1];v=k.NETINFO_ITEM(B,name);B.Add(v);nets[name]=v
 for node in children(n,'node'):pinmap[(one(node,'ref')[1],one(node,'pin')[1])]=name
# Coordinates in mm; 150 x 110 carrier; radio at front/top edge, power at rear.
pos={
 'J6':(50,51.5,0),'J7':(72.86,51.5,0),'J16':(83,70,0),
 'J1':(35,152,0),'J2':(54,152,0),'J3':(90,152,0),'J4':(119,152,0),
 'F1':(30,137,0),'D1':(46,136,0),'C1':(62,136,0),'C2':(73,136,90),
 'J5':(77,124,90),'U1':(101,130,0),'C3':(97,128,90),'C4':(105,128,90),
 'U8':(84,112,0),'C27':(80,110,90),'C28':(88,110,90),
 'J8':(95,56,90),'R1':(92,64,0),'R2':(92,67,0),'R3':(78,101,0),'R4':(78,105,0),'R20':(90,93,0),
 'J9':(160,107,90),'J10':(160,135,90),
 'U2':(142,101,0),'C5':(147,99,90),'C6':(151,101,90),'C7':(146,106,0),'C8':(127,94,0),'R5':(135,103,90),'C9':(131,103,90),'R6':(136,96,0),
 'U3':(142,130,0),'C10':(147,128,90),'C11':(151,130,90),'C12':(146,135,0),'C13':(154,120,0),'R7':(135,132,90),'C14':(131,132,90),'R8':(136,125,0),
 'U4':(118,112,0),'R9':(113,110,90),'R10':(125,113,90),'C15':(122,109,90),'R28':(128,119,0),'J11':(117,121,90),
 'U6':(113,78,0),'Y1':(110,65,0),'C17':(108,70,90),'C18':(118,70,90),'R15':(107,84,0),'C19':(118,83,90),'C20':(107,76,90),'C21':(123,83,90),
 'J14':(122,55,90),'J15':(146,55,90),'Q1':(126,63,0),'R16':(126,68,0),'Q2':(150,63,0),'R17':(145,64,0),
 'J17':(161,70,0),'J18':(151,70,0),'Q3':(145,79,0),'R18':(139,79,90),'Q4':(145,86,0),'R19':(139,86,90),
 'J12':(160,94,90),'J13':(160,146,90),'U5':(112,97,0),'C16':(116,92,0),'R11':(105,91,0),'R12':(101,95,0),'R13':(101,99,0),'R14':(105,103,0),
 'U7':(115,138,0),'C24':(119,134,0),'R22':(91,140,90),'R23':(95,140,90),'C22':(99,140,90),'R24':(105,140,90),'R25':(109,140,90),'C23':(105,145,0),
 'R26':(126,130,90),'C25':(124,134,90),'D2':(125,140,0),'R27':(132,140,90),'C26':(136,143,0),'D3':(140,149,0),
 'TP1':(78,137,0),'TP2':(148,144,0),'TP3':(111,128,0),'TP4':(105,123,0),'TP5':(126,106,0),'TP6':(112,150,0)
}
fpbase=Path('C:/Program Files/KiCad/10.0/share/kicad/footprints');fps={};pending=[]
for comp in children(one(netlist,'components'),'comp'):
 ref=one(comp,'ref')[1];v=one(comp,'value')[1];fpnode=one(comp,'footprint');fpname=fpnode[1] if fpnode else ''
 if not fpname:
  assert ref=='F1';fpname='TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal';pending.append('F1: temporary two-terminal placeholder; fuse holder not selected. Do not fabricate.')
 lib,name=fpname.split(':',1);f=k.FootprintLoad(str(R/(lib+'.pretty') if lib=='Robot_V1' else fpbase/(lib+'.pretty')),name);assert f,fpname
 f.SetReference(ref);f.SetValue(v);f.SetFPID(k.LIB_ID(lib,name));B.Add(f);x,y,rot=pos[ref];f.SetPosition(pt(x,y));f.SetOrientationDegrees(rot)
 path=one(one(comp,'sheetpath'),'tstamps')[1]+one(comp,'tstamps')[1];f.SetPath(k.KIID_PATH(path))
 for prop in children(comp,'property'):
  n=one(prop,'name')[1];vv=one(prop,'value')
  if n=='Sheetfile':f.SetSheetfile(vv[1])
  if n=='Sheetname':f.SetSheetname(vv[1])
 f.Value().SetVisible(False);f.Reference().SetTextSize(pt(.9,.9));f.Reference().SetTextThickness(mm(.14));f.Reference().SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T))
 f.Reference().SetPosition(pt(x,y-4 if ref.startswith(('U','F')) or (ref.startswith('J') and rot==0) else y-2.3))
 f.SetAttributes(f.GetAttributes() & ~k.FP_EXCLUDE_FROM_BOM)
 if ref=='U4':f.SetLocalClearance(mm(.15))
 for pad in f.Pads():
  n=pinmap.get((ref,pad.GetNumber()))
  if n:pad.SetNet(nets[n])
 if ref in ['R11','R12','R13','R14']:f.SetAttributes(f.GetAttributes()|k.FP_DNP)
 fps[ref]=f
for ref,x,y in [('Y1',112,61),('C17',105,70),('R2',96,67),('C7',147,108),('C12',147,137)]:fps[ref].Reference().SetPosition(pt(x,y))
assert set(pos)==set(fps),(set(pos)-set(fps),set(fps)-set(pos))
def line(a,b,layer=k.Edge_Cuts,width=.05):
 t=k.PCB_SHAPE();t.SetShape(k.SHAPE_T_SEGMENT);t.SetStart(pt(*a));t.SetEnd(pt(*b));t.SetLayer(layer);t.SetWidth(mm(width));B.Add(t)
def rect(x1,y1,x2,y2,layer=k.Dwgs_User):
 for a,b in [((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))]:line(a,b,layer,.15)
def text(s,x,y,size=1.2,layer=k.F_SilkS):
 t=k.PCB_TEXT(B);t.SetText(s);t.SetPosition(pt(x,y));t.SetTextSize(pt(size,size));t.SetTextThickness(mm(.16));t.SetLayer(layer);B.Add(t)
rect(20,50,170,160,k.Edge_Cuts)
for i,(x,y) in enumerate([(25,55),(165,55),(25,155),(165,155)],1):
 f=k.FootprintLoad(str(fpbase/'MountingHole.pretty'),'MountingHole_3.2mm_M3');f.SetReference('H'+str(i));f.SetPosition(pt(x,y));f.SetAttributes(f.GetAttributes()|k.FP_EXCLUDE_FROM_BOM|k.FP_EXCLUDE_FROM_POS_FILES|k.FP_BOARD_ONLY);f.Value().SetVisible(False);B.Add(f)
# Mechanical envelopes, not PCB fabrication outlines.
rect(48.73,50,74.13,112.74);rect(48,112.74,75,129)
text('ESP32-S3',61.4,78,1.5)
text('DEVKIT N8R8',61.4,82,1.1)
text('USB BELOW',61.4,108,1)
text('ROBOT V1',34,88,1.4)
text('LAYOUT ONLY',34,92,.9)
text('DEVKIT N8R8 / ROW SPACING 22.86mm',61.4,118,.9,k.Dwgs_User)
text('USB PLUG ACCESS - KEEP CLEAR',61.4,126,.9,k.Dwgs_User)
rect(48.73,43.5,74.13,50);text('ANTENNA OVERHANG',61.4,45,1,k.Dwgs_User)
# Explicit no-copper region immediately below overhanging antenna, excludes header pads.
z=k.ZONE(B);z.SetIsRuleArea(True);ls=k.LSET();ls.AddLayer(k.F_Cu);ls.AddLayer(k.B_Cu);z.SetLayerSet(ls)
z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowZoneFills(True);z.SetDoNotAllowPads(True);z.SetDoNotAllowFootprints(False)
poly=z.Outline();poly.NewOutline()
for x,y in [(52,50),(70.8,50),(70.8,56),(52,56)]:poly.Append(mm(x),mm(y))
B.Add(z)
# Reserve full mechanical DevKit/USB envelope from unrelated components via documentation.
text('ROBOT V1 / PCB DRAFT',35,78,1.2,k.Dwgs_User)
text('NOT FOR FABRICATION',40,119,1,k.Dwgs_User)
text('FUSE TBD',31,130,1,k.F_SilkS)
for s,x,y in [('BAT 8.4V MAX',39,158),('SWITCH',56,158),('6V BUCK I/O',98,158),('5V BUCK I/O',127,158),('UWB A',129,51.7),('UWB B',151,51.7),('TOF A',163,89.5),('TOF B',152,89.5),('CAM 18P',86,96),('E-STOP NC',117,125),('MOTOR L',158,111),('MOTOR R',158,139)]:text(s,x,y,.8)
# Bottom reference plane, subject to later routing and return-current review.
z=k.ZONE(B);z.SetLayer(k.B_Cu);z.SetNet(nets['GND']);z.SetLocalClearance(mm(.3));z.SetThermalReliefGap(mm(.3));z.SetThermalReliefSpokeWidth(mm(.35))
po=z.Outline();po.NewOutline()
for x,y in [(20.7,50.7),(169.3,50.7),(169.3,159.3),(20.7,159.3)]:po.Append(mm(x),mm(y))
B.Add(z)
B.BuildConnectivity()
k.ZONE_FILLER(B).Fill(B.Zones())
B.SetFileName(str(R/'Robot_V1.kicad_pcb'));k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),B)
report={'stage':'PLACEMENT DRAFT - UNROUTED - NOT FOR FABRICATION','board_mm':[150,110],'copper_layers':2,'schematic_footprints':len(fps),'mounting_holes':4,'tracks':0,'pending':pending,'devkit_row_pitch_mm':22.86,'devkit_pin_pitch_mm':2.54,'outside_modules':'UWB, ToF, camera, buck converters and battery holder are connected off-board; no direct module mounting promised.'}
(R/'review/PCB_draft_status.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
