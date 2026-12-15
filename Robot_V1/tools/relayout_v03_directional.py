"""Prepare a directional robot layout in temp; preserve the reviewed USB routes.

Front = top of board; left/right are viewed from above facing forward.
The canonical PCB is not overwritten by this placement/routing preparation.
"""
from pathlib import Path
import json, shutil, xml.etree.ElementTree as ET
import pcbnew as k

ROOT = Path(__file__).resolve().parents[1] / 'v0.3'
TMP = ROOT.parents[1] / 'temp/pcb-v03-directional'
TMP.mkdir(parents=True, exist_ok=True)
b = k.LoadBoard(str(ROOT / 'Robot_V1.kicad_pcb'))
mm = k.FromMM


def pt(x, y):
    return k.VECTOR2I(mm(x + 50), mm(y + 50))


def track(net, coords, width=.25, layer=k.F_Cu):
    for a, c in zip(coords, coords[1:]):
        t = k.PCB_TRACK(b)
        t.SetNet(b.FindNet(net)); t.SetLayer(layer); t.SetWidth(mm(width))
        t.SetStart(pt(*a)); t.SetEnd(pt(*c)); b.Add(t)


def via(net, x, y, diameter=.65, drill=.3):
    v = k.PCB_VIA(b); v.SetNet(b.FindNet(net)); v.SetPosition(pt(x, y))
    v.SetWidth(mm(diameter)); v.SetDrill(mm(drill)); v.SetViaType(k.VIATYPE_THROUGH)
    v.SetLayerPair(k.F_Cu, k.B_Cu); b.Add(v)


def text(value, x, y, size=.85, layer=k.F_SilkS):
    d = k.PCB_TEXT(b); d.SetText(value); d.SetPosition(pt(x, y))
    d.SetTextSize(k.VECTOR2I(mm(size), mm(size))); d.SetTextThickness(mm(.13))
    d.SetLayer(layer); b.Add(d)


old_tracks = list(b.GetTracks())
old_zones = list(b.Zones())
old_drawings = list(b.GetDrawings())
for t in old_tracks:
    if t.GetNetname() not in {'USB_DP_PORT','USB_DM_PORT','USB_DP_MCU','USB_DM_MCU'}:
        b.Remove(t)
for z in old_zones:
    if not z.GetIsRuleArea(): b.Remove(z)
for d in old_drawings:
    if isinstance(d, k.PCB_TEXT): b.Remove(d)

xml = ET.parse(ROOT / 'review/Netlist.xml')
pinmap = {}
for n in xml.findall('./nets/net'):
    name = n.get('name')
    if b.FindNet(name) is None: b.Add(k.NETINFO_ITEM(b, name))
    for node in n.findall('node'): pinmap[node.get('ref'), node.get('pin')] = name
fps = {f.GetReference(): f for f in b.GetFootprints()}
for c in xml.findall('./components/comp'):
    ref = c.get('ref')
    if ref not in fps:
        lib, name = c.findtext('footprint').split(':', 1)
        f = k.FootprintLoad(str(ROOT / 'Robot_V1.pretty'), name)
        assert f is not None
        b.Add(f); f.SetReference(ref); f.SetFPID(k.LIB_ID(lib, name)); fps[ref] = f
    f = fps[ref]; f.SetValue(c.findtext('value'))
    f.SetPath(k.KIID_PATH(c.find('sheetpath').get('tstamps') + c.findtext('tstamps').strip().split()[0]))
    dnp = any(p.get('name') == 'dnp' for p in c.findall('property'))
    f.SetAttributes((f.GetAttributes() | k.FP_DNP) if dnp else (f.GetAttributes() & ~k.FP_DNP))
    f.Value().SetVisible(False)
    for p in f.Pads():
        p.SetNet(b.FindNet(pinmap[ref, p.GetNumber()])) if (ref, p.GetNumber()) in pinmap else p.SetNetCode(0)

# Edge connectors, clear front buttons and a central two-camera bay.
positions = {
    'SW1':(66,6.5,0), 'SW2':(83,6.5,0),
    'J14':(4,36,0), 'J15':(96,23,0),
    'J12':(4,55.5,0), 'J13':(96,57,0),
    'J9':(5,69,270), 'J10':(95,77,90),
    'J17':(55,17,90), 'J18':(78,17,90), 'J8':(74,25,90),
    'J20':(54,25,90), 'J11':(96,43,0),
    'J22':(48,42,0), 'J23':(58,42,0),
    'JP1':(42,42,0), 'JP2':(64,42,0), 'JP3':(51,59,0),
    'C34':(44,50,90), 'C40':(62,50,90), 'R44':(46,60,0), 'R45':(46,63,0),
    'U16':(64,34,0), 'C37':(68,29,0), 'U18':(51,34,0), 'C39':(47,34,90), 'R54':(50,37,0),
    'U15':(77,36,0), 'C36':(80,31,0), 'U17':(85,36,0), 'C38':(89,36,0),
    'R52':(84,31,0), 'R53':(88,31,0), 'R58':(85,40,0),
    'R55':(72,45,0), 'R56':(72,48,0),
    'Q1':(10,43,0), 'R16':(10,39,0), 'Q2':(89,22,0), 'R17':(89,27,0),
    'U5':(82,48,0), 'C16':(84,43,0), 'R11':(88,44,90), 'R12':(88,48,90), 'R13':(88,52,90), 'R14':(88,56,90),
    'Q3':(75,21.5,0), 'R18':(69,21,0),
    'Q4':(92,49,0), 'R19':(92,53,0),
    'U4':(60,71,0), 'U11':(52,71,0), 'U10':(53,80,0),
    'C15':(64,66,90), 'C32':(48,71,90), 'C31':(49,80,90),
    'R38':(57,76,0), 'R39':(61,80,90), 'R40':(53,85,0),
    'R3':(68,52,0), 'R9':(74,52,0), 'R4':(67,66,0), 'R10':(66,72,0), 'TP5':(65,76,0),
    'U2':(20,73,0), 'C5':(27,69,90), 'C6':(27.1,73.325,0), 'C7':(27,76,90),
    'C8':(34,72,0), 'C9':(13,61,90), 'R5':(13,74,90), 'R6':(14.5,69,0),
    'R27':(34,57,0), 'R49':(34,61,90), 'R51':(43,57,90), 'D3':(39,54,0),
    'R24':(39,65,90), 'R25':(44,66,0), 'C23':(43,70,0),
    'R41':(15,65,0), 'R43':(20,65,0),
    'U3':(80,73,0), 'C10':(87,69,90), 'C11':(87.1,73.325,0), 'C12':(87,76,90),
    'C13':(72,81,0), 'C14':(69,69,90), 'R7':(73,74,90), 'R8':(73,69,0),
    'R42':(78,65,0), 'R28':(83,65,0),
    'D1':(25,83,0), 'C1':(12,83,0), 'C2':(32,81,90),
    'U1':(40,80,0), 'C3':(36,80,90), 'C4':(44,80,90), 'C21':(44,84,90),
    'TP1':(34,85,0), 'TP2':(64,85,0), 'TP3':(37,86.5,0), 'TP4':(48,86,0), 'TP6':(23,61,0),
    'J1':(5,95,0), 'J2':(18,95,0), 'J19':(31,95,0), 'J4':(54,95,0), 'J3':(77,95,0),
    'H3':(4,84,0), 'H4':(96,84,0),
}
for ref,(x,y,angle) in positions.items():
    fps[ref].SetOrientationDegrees(angle); fps[ref].SetPosition(pt(x,y))

# Preserve short reference-layout charge-pump/EP escape connections locally.
for side, x in [('L',20), ('R',80)]:
    y=73
    for dy in [-3.8,3.8]:
        track('GND',[(x,y),(x,y+dy)],1.5)
        for dx in [-1,0,1]: via('GND',x+dx,y+dy)
        track('GND',[(x-1,y+dy),(x+1,y+dy)],.65)
    track('CP_'+side+'_VCP',[(x+2.9,y+.325),(x+6.15,y+.325)],.2)
    track('VMOTOR_6V',[(x+2.9,y+.975),(x+4.45,y+.975)],.3)
    via('VMOTOR_6V',x+4.45,y+.975)
    track('MOTOR_'+side+'_OUT1',[(x-2.9,y+2.275),(x-3.6,y+2.275),(x-4.5,y+3.175)],.4)
    via('MOTOR_'+side+'_OUT1',x-4.5,y+3.175,.8,.4)
    track('MOTOR_'+side+'_OUT2',[(x+2.9,y+1.625),(x+4.1,y+1.625),(x+5.4,y+2.925)],.3)
    via('MOTOR_'+side+'_OUT2',x+5.4,y+2.925,.8,.4)
for x in [27.5,33.5]:
    track('GND',[(30.5,9.46),(x,9.46)],.6); via('GND',x,9.46)
track('GND',[(53,80),(53,82.5)],.6); via('GND',53,82.5)
track('+3V3_MCU',[(58.45,70.75),(57.2,70.75)],.2)
track('+3V3_MCU',[(61.55,70.75),(62.45,70.75),(62.45,70.25),(61.55,70.25)],.2)
# Narrow supply escapes at SOT23/SMD pins lead to the wider 5V camera bus.
for ref in ['U1']:
    for p in fps[ref].Pads():
        if p.GetNetname()=='+5V_SYS':
            x=k.ToMM(p.GetPosition().x)-50; y=k.ToMM(p.GetPosition().y)-50
            track('+5V_SYS',[(x,y),(x-1.5,y)],.35)

for label,x,y,size in [
    ('FRONT',48,2,1),('RESET',66,12,.95),('BOOT',83,12,.95),
    ('UWB LEFT',11,34,.9),('UWB RIGHT',88,12,.9),
    ('ENC L',6,54,.85),('ENC R',94,54,.85),('MOTOR L',7,80,.9),('MOTOR R',93,80,.9),
    ('TOF FRONT',62,20,.8),('TOF REAR',85,20,.8),('ESTOP NC',90,48,.8),
    ('CAM A',48,39,.9),('CAM B',58,39,.9),('5V 3V3-UART',53,55,.75),
    ('PWR A',41,39,.75),('PWR B',65,39,.75),('UART A',55,58,.7),('UART B',55,66,.7),
    ('DATA USB',9,27,.8),('UART DEBUG',60,28,.8),
    ('BATT',9,88,.8),('SW LOOP',23,88,.8),('3V3 I/O',41,88,.8),('5V I/O',64,88,.8),('6V I/O',87,88,.8),
    ('ROBOT V1 v0.3 / TEAM 55',40,96,1),('DRAFT - DO NOT FABRICATE',67,98,.75),
]: text(label,x,y,size)
text('FRONT: +Y IN VEHICLE / TOP OF THIS DRAWING',50,-9,1,k.Dwgs_User)
text('CAMERA HEADERS: 1=5V 2=GND 3=RX 4=TX 5=NC',50,105,1,k.Dwgs_User)
b.BuildConnectivity()
out=TMP/'directional.kicad_pcb'
k.SaveBoard(str(out),b)
project=json.loads((ROOT/'Robot_V1.kicad_pro').read_text())
nc=project['net_settings']['classes'][0]
project['net_settings']['classes']=[c for c in project['net_settings']['classes'] if c['name'] not in ('CameraPower','AuxPower')]
project['net_settings']['classes'] += [dict(nc,name='CameraPower',track_width=.8),dict(nc,name='AuxPower',track_width=1.2)]
patterns=project['net_settings']['netclass_patterns']
patterns[:]=[p for p in patterns if p['pattern'] not in ['+5V_SYS','+5V_CAM','+5V_CAM_B']]
patterns += [{'pattern':'+5V_SYS','netclass':'AuxPower'},{'pattern':'+5V_CAM','netclass':'CameraPower'},{'pattern':'+5V_CAM_B','netclass':'CameraPower'}]
(TMP/'directional.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
(TMP/'fp-lib-table').write_text('(fp_lib_table (lib (name "Robot_V1") (type "KiCad") (uri "'+str(ROOT/'Robot_V1.pretty').replace('\\','/')+'") (options "") (descr "")))\n')
b=k.LoadBoard(str(out)); k.ExportSpecctraDSN(b,str(TMP/'directional.dsn'))
dsn=TMP/'directional.dsn';s=dsn.read_text().replace('(type route)','(type protect)')
s=s.replace('150000 -150000  50000 -150000  50000 -50000  150000 -50000\n            150000 -150000','149700 -149700  50300 -149700  50300 -50300  149700 -50300\n            149700 -149700')
dsn.write_text(s)
from route_v03_camera_power import set_camera_power_rules
set_camera_power_rules(dsn,dsn)
print(f'Directional seed: {len(fps)} footprints; {len(positions)} moved/added; USB routes preserved.')
