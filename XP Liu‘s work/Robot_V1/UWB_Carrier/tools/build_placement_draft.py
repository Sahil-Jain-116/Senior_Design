"""Create confirmed module placement, before route_carrier.py builds the routes.

Refuse to overwrite CAD not matching the last generated hash. The user confirmed
the module BACK photo, resolving the top-view geometry used by the footprint.
"""
from pathlib import Path
import json, csv, uuid, hashlib
import pcbnew as p

ROOT=Path(__file__).resolve().parents[1]
NS=uuid.UUID('cd044eb6-c319-4aaa-b4e2-e62366414140')
uid=lambda x:str(uuid.uuid5(NS,x))
path=ROOT/'UWB_Carrier.kicad_pcb'
manifest=ROOT/'review/placement_hash.json'
if path.exists():
    if not manifest.exists() or json.loads(manifest.read_text())['sha256']!=hashlib.sha256(path.read_bytes()).hexdigest():
        raise SystemExit('Existing PCB has manual changes or no manifest; refusing overwrite.')
b=p.BOARD();b.SetCopperLayerCount(2)
b.GetDesignSettings().SetBoardThickness(p.FromMM(1.6))
settings=b.GetDesignSettings();settings.m_MinClearance=p.FromMM(.2);settings.m_TrackMinWidth=p.FromMM(.25);settings.m_CopperEdgeClearance=p.FromMM(.5);settings.m_ViasMinSize=p.FromMM(.65);settings.m_MinThroughDrill=p.FromMM(.3)
tb=b.GetTitleBlock();tb.SetTitle('MAUWBM carrier - placement proposal');tb.SetRevision('0.1-PLACEMENT');tb.SetDate('2026-10-29');tb.SetComment(0,'NOT FOR FABRICATION - MODULE PADS AND ROUTING ABSENT');b.SetTitleBlock(tb)
def pos(x,y):return p.VECTOR2I(p.FromMM(x+50),p.FromMM(y+50))
def line(x1,y1,x2,y2,layer,width=.15):
    a=p.PCB_SHAPE();a.SetShape(p.SHAPE_T_SEGMENT);a.SetStart(pos(x1,y1));a.SetEnd(pos(x2,y2));a.SetLayer(layer);a.SetWidth(p.FromMM(width));b.Add(a)
def box(x1,y1,x2,y2,layer,width=.15):
    for coords in [(x1,y1,x2,y1),(x2,y1,x2,y2),(x2,y2,x1,y2),(x1,y2,x1,y1)]:line(*coords,layer,width)
def text(s,x,y,size=.8,layer=p.Dwgs_User):
    if layer==p.F_SilkS:size=max(size,.8)
    a=p.PCB_TEXT(b);a.SetText(s);a.SetPosition(pos(x,y));a.SetTextSize(p.VECTOR2I(p.FromMM(size),p.FromMM(size)));a.SetTextThickness(p.FromMM(.12));a.SetLayer(layer);b.Add(a)
conns={(r['Reference'],r['Pin']):r['Net'] for r in csv.DictReader((ROOT/'Connections.csv').open(encoding='utf-8-sig'))}
nets={}
for name in sorted(set(conns.values())):
    n=p.NETINFO_ITEM(b,name);b.Add(n);nets[name]=n
def fp(ref,name,x,y,angle=0,value=None):
    f=p.FootprintLoad(str(ROOT/'UWB_Carrier.pretty'),name)
    assert f is not None,name
    f.SetReference(ref);f.SetValue(value or name);f.SetPosition(pos(x,y));f.SetOrientationDegrees(angle)
    f.SetFPID(p.LIB_ID('UWB_Carrier',name))
    if not ref.startswith('H'):
        k=p.KIID_PATH();k.push_back(p.KIID(uid('root')));k.push_back(p.KIID(uid(ref)));f.SetPath(k)
    for pad in f.Pads():
        n=conns.get((ref,pad.GetNumber()))
        if n:pad.SetNet(nets[n])
    else:
        f.SetBoardOnly(True)
    f.Value().SetVisible(False)
    f.Reference().SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)))
    f.Reference().SetTextThickness(p.FromMM(.12))
    f.Reference().SetPosition(pos(x,y-2))
    b.Add(f)
    return f

# Coordinates are a review proposal within the user-approved approximate size.
box(0,0,32,40,p.Edge_Cuts,.05)
fp('H1','MountingHole_3p2',3.5,36.5).Reference().SetVisible(False)
fp('H2','MountingHole_3p2',28.5,36.5).Reference().SetVisible(False)
header=fp('J1','Header_1x06_MainBoard',9.65,36,90,'MAIN 3V3 / UART')
header.Reference().SetPosition(pos(16,39))
header.Reference().SetTextAngle(p.EDA_ANGLE(0,p.DEGREES_T))
module=fp('U1','MAUWBM_Manual_Numbering',5.5,19.5,0,'MAUWBM')
module.Reference().SetPosition(pos(22,21.3))
cap=fp('C4','CP_D8_P2p5_3p5_MainBoard',12.5,25,0,'100u')
cap.Reference().SetPosition(pos(14.25,30))
c3=fp('C3','C_1206_MainBoard',29.5,3.3,270,'100n')
c3.Reference().SetTextAngle(p.EDA_ANGLE(0,p.DEGREES_T))
c3.Reference().SetPosition(pos(29.5,7))
sw=fp('SW1','Reset_MainBoard',25.5,29.5,0,'RESET OPTIONAL')
sw.Reference().SetPosition(pos(25.5,34))
sw.SetDNP(True)
test=fp('J2','SWD_4_TestPads',10,32.3,0,'SWD TEST PADS')
test.Reference().SetVisible(False);test.SetDNP(True)
for i,y in enumerate([23,29],1):
    d=fp('D'+str(i),'LED_1206',2.9,y,0,['PWR','RUN'][i-1])
    r=fp('R'+str(i),'R_0805_MainBoard',7.7,y,180,'2.2k')
    d.SetDNP(True);r.SetDNP(True)
    d.Reference().SetVisible(False)
    r.Reference().SetPosition(pos(7.7,y+1.7))
    r.Reference().SetTextAngle(p.EDA_ANGLE(0,p.DEGREES_T))
    text(['PWR','RUN'][i-1],2.9,y-1.8,.8,p.F_SilkS)
    # LEDs/resistors below the module region are provisional and will move once
    # the real module lands and antenna boundary are verified.

# Assembly outline and antenna region for user review.
box(5.5,-10.5,26.5,19.5,p.Dwgs_User,.2)
line(5.5,-.3,26.5,-.3,p.Dwgs_User,.2)
text('MAUWBM 30 x 21',16,-8,1)
text('ANTENNA OVERHANG 10.5 mm',16,-5,.7)
text('TOP / ASSEMBLY VIEW',16,7,.9)
text('3V3 PINS 1/2 ON RIGHT',16,10,.8)
text('UWB 3V3 ONLY',16,38,.8,p.F_SilkS)
header.Reference().SetVisible(False)
for i,label in enumerate(['V','G','C','D']):text(label,10+2.54*i,34,.65,p.F_SilkS)
text('1',7.3,36,.8,p.F_SilkS)
text('REVIEW DRAFT - NOT RELEASED FOR FABRICATION',16,43,.75)
text('32 x 40 mm PCB; assembled outline 32 x 50.5 mm',16,45,.7)
text('Keep antenna clear of main PCB, wiring and mounting metal.',16,47,.65)
p.SaveBoard(str(path),b)
manifest.write_text(json.dumps({'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'status':'MODULE PLACED; ROUTING NEXT','outline_mm':[32,40],'module_outline_only':False,'module_land_pattern_missing':False,'tracks':len(list(b.GetTracks()))},indent=2))
print('Saved confirmed module placement; run route_carrier.py for routing.')
