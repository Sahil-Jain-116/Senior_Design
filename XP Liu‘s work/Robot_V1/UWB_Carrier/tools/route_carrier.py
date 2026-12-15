"""Route the confirmed carrier and fill ground; save only in the carrier folder."""
from pathlib import Path
import sys,json,hashlib,math,csv,xml.etree.ElementTree as ET
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'tools'))
from v04_geometry import Geometry,add_path
path=ROOT/'UWB_Carrier.kicad_pcb';manifest=ROOT/'review/placement_hash.json'
assert json.loads(manifest.read_text())['sha256']==hashlib.sha256(path.read_bytes()).hexdigest(),'Manual PCB changes detected'
b=p.LoadBoard(str(path))
assert not list(b.GetTracks()),'Start from reviewed placement, not an already routed board'
def v(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
class LocalGeometry(Geometry):
    def clear(self,shape,x,y,all_layers=False):
        margin=.5+self.width/2+.01
        if not (50+margin<x<82-margin and 50+margin<y<90-margin):return False
        return super().clear(shape,x,y,all_layers)
    def via_ok(self,x,y):
        return 50.9<x<81.1 and 50.9<y<89.1 and super().via_ok(x,y)
def via(net,pt):
    a=p.PCB_VIA(b);a.SetPosition(pt);a.SetWidth(p.FromMM(.7));a.SetDrill(p.FromMM(.3));a.SetViaType(p.VIATYPE_THROUGH);a.SetLayerPair(p.F_Cu,p.B_Cu);a.SetNet(b.FindNet(net));b.Add(a)
def link(net,a,c,width,layer=p.F_Cu):
    g=LocalGeometry(b,net,layer,width)
    pts=g.search(a,c,radius=45)
    add_path(b,net,pts,width,layer)
def escape(net,pt,width):
    g=LocalGeometry(b,net,p.F_Cu,width);pts=g.search(pt,None,radius=4)
    add_path(b,net,pts,width,p.F_Cu);via(net,pts[-1]);return pts[-1]
pads={}
for f in b.GetFootprints():
    for a in f.Pads():
        if a.GetNetname():pads.setdefault(a.GetNetname(),[]).append(a)
def dist(a,c):return math.hypot(a.x-c.x,a.y-c.y)
for net in ['PWR_ANODE','RUN_ANODE','V_MODULE','RESET_WAKE','HOST_TX_MODULE_RX','HOST_RX_MODULE_TX','SWCLK','SWDIO','RUN_LED']:
    group=pads[net];done=[group[0].GetPosition()];todo=[a.GetPosition() for a in group[1:]]
    width=.65 if net=='V_MODULE' else .3
    while todo:
        _,i,a,c=min((dist(a,c),i,a,c) for i,c in enumerate(todo) for a in done)
        try:link(net,a,c,width)
        except RuntimeError:
            aa=escape(net,a,width);cc=escape(net,c,width)
            link(net,aa,cc,width,p.B_Cu)
        done.append(c);todo.pop(i)
    print('Routed',net,flush=True)
# Every top-side ground terminal gets a local via to the back ground plane.
for a in pads['GND']:
    if a.GetAttribute()==p.PAD_ATTRIB_PTH:continue
    escape('GND',a.GetPosition(),.5)
for layer in [p.F_Cu,p.B_Cu]:
    z=p.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet('GND'));z.SetLocalClearance(p.FromMM(.25));z.SetPadConnection(p.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(p.FromMM(.25));z.SetThermalReliefSpokeWidth(p.FromMM(.3));z.SetMinThickness(p.FromMM(.2))
    poly=z.Outline();poly.NewOutline()
    for x,y in [(50.5,50.5),(81.5,50.5),(81.5,89.5),(50.5,89.5)]:poly.Append(int(p.FromMM(x)),int(p.FromMM(y)))
    b.Add(z)
b.GetTitleBlock().SetTitle('MAUWBM carrier - routed review draft')
b.GetTitleBlock().SetRevision('0.2-REVIEW');b.GetTitleBlock().SetComment(0,'POWER VALIDATION AND DIMENSION REVIEW OPEN')
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones())
# Preserve exact schematic net names, including explicitly unconnected pins.
values={r['Reference']:r['Value'] for r in csv.DictReader((ROOT/'Draft_References.csv').open(encoding='utf-8-sig'))}
exact={}
for net in ET.parse(ROOT/'review/Netlist.xml').findall('./nets/net'):
    for node in net.findall('node'):exact[(node.get('ref'),node.get('pin'))]=net.get('name')
for net in list(b.GetNetsByNetcode().values()):
    if net.GetNetCode()!=0 and not net.GetNetname().startswith('/'):
        net.SetNetname('/'+net.GetNetname())
for f in b.GetFootprints():
    if f.GetReference() in values:f.SetValue(values[f.GetReference()])
    for a in f.Pads():
        name=exact.get((f.GetReference(),a.GetNumber()))
        if name and a.GetNetCode()==0:
            n=p.NETINFO_ITEM(b,name);b.Add(n);a.SetNet(n)
b.BuildConnectivity();p.SaveBoard(str(path),b)
report={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'status':'ROUTED REVIEW DRAFT; DRC NEXT','outline_mm':[32,40],'assembly_mm':[32,50.5],'module_outline_only':False,'module_land_pattern_missing':False,'tracks':len(list(b.GetTracks()))}
manifest.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
