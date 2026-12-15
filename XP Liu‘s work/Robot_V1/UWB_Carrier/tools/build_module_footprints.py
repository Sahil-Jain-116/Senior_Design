"""Convert vendor pad geometry to manual numbering after user face confirmation."""
from pathlib import Path
import xml.etree.ElementTree as ET
import json
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'sources/Makerfabs_MaUWB_ESP32S3_v1p2.brd'
doc=ET.parse(src)
pkg=doc.find('.//library[@name="sale"]/packages/package[@name="UWB"]')
assert pkg is not None
mapping={**{i:i+8 for i in range(1,9)},**{i:17-i for i in range(9,17)}}
def v(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def line(f,a,b,layer,width=.12):
    s=p.PCB_SHAPE(f);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(v(*a));s.SetEnd(v(*b));s.SetLayer(layer);s.SetWidth(p.FromMM(width));f.Add(s)
def box(f,x1,y1,x2,y2,layer,width=.12):
    for a,b in [((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))]:line(f,a,b,layer,width)
def pad(f,n,x,y,w,h,roundrect=True):
    a=p.PAD(f);a.SetNumber(str(n));a.SetAttribute(p.PAD_ATTRIB_SMD)
    a.SetShape(p.PAD_SHAPE_ROUNDRECT if roundrect else p.PAD_SHAPE_CIRCLE)
    a.SetPosition(v(x,y));a.SetSize(v(w,h));layers=p.LSET();layers.AddLayer(p.F_Cu);layers.AddLayer(p.F_Mask);a.SetLayerSet(layers)
    if roundrect:a.SetRoundRectRadiusRatio(.05)
    f.Add(a)
f=p.FOOTPRINT(None);f.SetFPID(p.LIB_ID('UWB_Carrier','MAUWBM_Manual_Numbering'));f.SetAttributes(p.FP_SMD)
f.SetLibDescription('Makerfabs MAUWBM: vendor Eagle UWB geometry, manual numbering; user confirmed back-view photo 2026-10-29. Hand solder, no paste apertures.')
rows=[]
for a in pkg.findall('smd'):
    n=int(a.get('name'));x=float(a.get('x'));y=-float(a.get('y'))
    w=float(a.get('dx'));h=float(a.get('dy'))
    pad(f,mapping[n],x,y,w,h)
    rows.append({'vendor_pad':n,'manual_pin':mapping[n],'x_mm':x,'y_mm':y,'size_mm':[w,h]})
box(f,0,-30,21,0,p.F_Fab)
line(f,(0,-19.8),(21,-19.8),p.F_Fab)
box(f,-1.35,-30.25,22.35,.25,p.F_CrtYd,.05)
# Avoid silk running across exposed module pads.
line(f,(0,-1.8),(0,0),p.F_SilkS);line(f,(0,0),(21,0),p.F_SilkS);line(f,(21,0),(21,-1.8),p.F_SilkS)
f.Reference().SetText('U1');f.Reference().SetPosition(v(10.5,1.2));f.Reference().SetTextSize(v(.9,.9));f.Reference().SetTextThickness(p.FromMM(.12))
f.Value().SetText('MAUWBM');f.Value().SetPosition(v(10.5,-10));f.Value().SetVisible(False)
p.FootprintSave(str(ROOT/'UWB_Carrier.pretty'),f)
assert {r['manual_pin'] for r in rows}==set(range(1,17))
assert [(r['manual_pin'],r['x_mm']) for r in rows if r['manual_pin'] in (1,2)]==[(2,21.0),(1,21.0)]
(ROOT/'review/Module_Pad_Map.json').write_text(json.dumps({'user_confirmation':'Product matches; manual numbered photo is BACK view.','top_view':'Antenna up, pins 1/2 RIGHT, pin 9 LEFT.','origin':'Module bottom left in top assembly view; KiCad y increases downward.','rows':rows},indent=2))
f=p.FOOTPRINT(None);f.SetFPID(p.LIB_ID('UWB_Carrier','SWD_4_TestPads'));f.SetAttributes(p.FP_SMD)
f.SetLibDescription('Four 1.5 mm bare solder test pads at 2.54 mm pitch; no connector required.')
for i in range(4):pad(f,i+1,2.54*i,0,1.5,1.5,False)
box(f,-1,-1,8.62,1,p.F_CrtYd,.05)
f.Reference().SetText('J2');f.Reference().SetPosition(v(3.81,1.6));f.Reference().SetTextSize(v(.7,.7));f.Reference().SetTextThickness(p.FromMM(.12));f.Value().SetVisible(False)
p.FootprintSave(str(ROOT/'UWB_Carrier.pretty'),f)
print('Created mapped MAUWBM footprint and four SWD test pads.')

