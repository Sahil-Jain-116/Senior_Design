"""Prepare a second routing pass with explicit driver necks and supply width."""
from pathlib import Path
import json
import pcbnew as k
ROOT=Path(__file__).resolve().parents[1]/'v0.3';TMP=ROOT.parents[1]/'temp'/'pcb-v03'
b=k.LoadBoard(str(TMP/'seed.kicad_pcb'))
original_tracks=list(b.GetTracks())
for z in list(b.Zones()):
    if not z.GetIsRuleArea():b.Remove(z)
def pt(x,y):return k.VECTOR2I(k.FromMM(x+50),k.FromMM(y+50))
def track(net,coords,width):
    for a,c in zip(coords,coords[1:]):
        t=k.PCB_TRACK(b);t.SetNet(b.FindNet(net));t.SetLayer(k.F_Cu);t.SetWidth(k.FromMM(width));t.SetStart(pt(*a));t.SetEnd(pt(*c));b.Add(t)
def via(net,x,y):
    v=k.PCB_VIA(b);v.SetPosition(pt(x,y));v.SetWidth(k.FromMM(.8));v.SetDrill(k.FromMM(.4));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetNet(b.FindNet(net));b.Add(v)
# Remove the incomplete power tracks; route from explicitly necked power pins.
power=['VMOTOR_6V','MOTOR_L_OUT1','MOTOR_L_OUT2','MOTOR_R_OUT1','MOTOR_R_OUT2']
for t in original_tracks:
    if t.GetNetname() in power:b.Remove(t)
    elif not isinstance(t,k.PCB_VIA) and t.GetWidth()<k.FromMM(.16):t.SetWidth(k.FromMM(.16))
for side,y in [('L',62),('R',82)]:
    track('MOTOR_'+side+'_OUT1',[(74.1,y+2.275),(73.4,y+2.275),(72.5,y+3.175)],.4);via('MOTOR_'+side+'_OUT1',72.5,y+3.175)
    track('MOTOR_'+side+'_OUT2',[(79.9,y+1.625),(81.1,y+1.625),(82.4,y+2.925)],.4);via('MOTOR_'+side+'_OUT2',82.4,y+2.925)
    track('VMOTOR_6V',[(79.9,y+.975),(80.85,y+.975),(81.45,y+.375)],.4);via('VMOTOR_6V',81.45,y+.375)
# Latch supply/D input escape: the pad-pitch neck is explicitly narrower than the trunk.
track('+3V3_MCU',[(51.45,51.75),(50.2,51.75)],.2)
track('+3V3_MCU',[(54.55,51.75),(55.45,51.75),(55.45,51.25),(54.55,51.25)],.2)
b.BuildConnectivity();k.SaveBoard(str(TMP/'refine.kicad_pcb'),b)
p=json.loads((TMP/'seed.kicad_pro').read_text())
for c in p['net_settings']['classes']:
    if c['name']=='Supply':c['track_width']=.35
(TMP/'refine.kicad_pro').write_text(json.dumps(p,indent=2)+'\n')
# Reload to pick up project net classes.
b=k.LoadBoard(str(TMP/'refine.kicad_pcb'));k.ExportSpecctraDSN(b,str(TMP/'refine.dsn'))
f=TMP/'refine.dsn';s=f.read_text()
# Reserve an extra 0.3mm at the routing boundary for the 0.5mm copper-edge rule.
s=s.replace('150000 -150000  50000 -150000  50000 -50000  150000 -50000\n            150000 -150000','149700 -149700  50300 -149700  50300 -50300  149700 -50300\n            149700 -149700')
s=s.replace('(type route)','(type protect)')
f.write_text(s)
print('Second-pass seed ready')
