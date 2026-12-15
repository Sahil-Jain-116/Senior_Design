"""Apply the reviewed schematic ECO to the routed working board, in temp only."""
from pathlib import Path
import json, shutil, xml.etree.ElementTree as ET
import pcbnew as k
ROOT=Path(__file__).resolve().parents[1]/'v0.3';TMP=ROOT.parents[1]/'temp'/'pcb-v03'
b=k.LoadBoard(str(TMP/'pass2.kicad_pcb')); tracks=list(b.GetTracks())
fps={f.GetReference():f for f in b.GetFootprints()}
xml=ET.parse(ROOT/'review/Netlist.xml')
pinmap={(p.get('ref'),p.get('pin')):n.get('name') for n in xml.findall('./nets/net') for p in n.findall('node')}
for c in xml.findall('./components/comp'):
    f=fps[c.get('ref')];f.SetValue(c.findtext('value'))
    for p in f.Pads():
        if (f.GetReference(),p.GetNumber()) in pinmap:p.SetNet(b.FindNet(pinmap[f.GetReference(),p.GetNumber()]))
# Courtyard graphics are synchronized separately from the saved native library.
reroute={'CURRENT_L_FILTER','CURRENT_R_FILTER','CURRENT_L_ADC','CURRENT_R_ADC','CP_L_VCP','CP_R_VCP','CP_L_H','CP_R_H','CP_L_L','CP_R_L','VMOTOR_6V','MOTOR_L_OUT2','MOTOR_R_OUT2'}
for t in tracks:
    if t.GetNetname() in reroute:b.Remove(t)
    elif not isinstance(t,k.PCB_VIA) and t.GetWidth()<k.FromMM(.16):t.SetWidth(k.FromMM(.16))
for z in list(b.Zones()):
    if not z.GetIsRuleArea():b.Remove(z)
def pt(x,y):return k.VECTOR2I(k.FromMM(x+50),k.FromMM(y+50))
def track(net,pts,w=.2,layer=k.F_Cu):
    for a,c in zip(pts,pts[1:]):
        t=k.PCB_TRACK(b);t.SetNet(b.FindNet(net));t.SetStart(pt(*a));t.SetEnd(pt(*c));t.SetWidth(k.FromMM(w));t.SetLayer(layer);b.Add(t)
def via(net,x,y):
    t=k.PCB_VIA(b);t.SetPosition(pt(x,y));t.SetNet(b.FindNet(net));t.SetWidth(k.FromMM(.65));t.SetDrill(k.FromMM(.3));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);b.Add(t)
for side,y,ref in [('L',62,'C6'),('R',82,'C11')]:
    f=fps[ref];f.SetOrientationDegrees(0);f.SetPosition(pt(84.1,y+.325))
    net='CP_'+side+'_VCP'
    track(net,[(79.9,y+.325),(83.15,y+.325)],.2)
    track('VMOTOR_6V',[(79.9,y+.975),(81.45,y+.975)],.3);via('VMOTOR_6V',81.45,y+.975)
    track('MOTOR_'+side+'_OUT2',[(79.9,y+1.625),(81.1,y+1.625),(82.4,y+2.925)],.3);via('MOTOR_'+side+'_OUT2',82.4,y+2.925)
b.BuildConnectivity();k.SaveBoard(str(TMP/'eco.kicad_pcb'),b)
shutil.copyfile(TMP/'pass2.kicad_pro',TMP/'eco.kicad_pro')
k.ExportSpecctraDSN(b,str(TMP/'eco.dsn'))
p=TMP/'eco.dsn';s=p.read_text();s=s.replace('150000 -150000  50000 -150000  50000 -50000  150000 -50000\n            150000 -150000','149700 -149700  50300 -149700  50300 -50300  149700 -50300\n            149700 -149700');p.write_text(s)
print('ECO board and routing input written')
