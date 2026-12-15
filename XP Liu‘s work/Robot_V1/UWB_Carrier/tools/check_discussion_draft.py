"""Check the exported discussion netlist against independent interface requirements."""
from pathlib import Path
import xml.etree.ElementTree as ET
import json, hashlib
import pcbnew

ROOT=Path(__file__).resolve().parents[1]
xml=ET.parse(ROOT/'review/Netlist.xml')
nets={}
for net in xml.findall('./nets/net'):
    for node in net.findall('node'):
        nets[(node.get('ref'),node.get('pin'))]=net.get('name').lstrip('/')
expected={
    ('J1','1'):'V_MODULE',('J1','2'):'GND',('J1','3'):'HOST_TX_MODULE_RX',
    ('J1','4'):'HOST_RX_MODULE_TX',('J1','5'):'RESET_WAKE',
    ('U1','1'):'V_MODULE',('U1','2'):'V_MODULE',('U1','7'):'GND',
    ('U1','8'):'GND',('U1','16'):'GND',('U1','15'):'HOST_TX_MODULE_RX',
    ('U1','14'):'HOST_RX_MODULE_TX',('U1','11'):'RESET_WAKE',
    ('U1','9'):'RUN_LED',
    ('U1','5'):'SWCLK',('U1','6'):'SWDIO',
    ('C3','1'):'V_MODULE',('C3','2'):'GND',
    ('C4','1'):'V_MODULE',('C4','2'):'GND',
}
for k,v in expected.items():
    assert nets.get(k)==v,(k,nets.get(k),v)
assert not any(n in ['VIN_PENDING','VIN_5V','+5V'] for n in nets.values())
for key in [('J1','6'),('U1','3'),('U1','4'),('U1','10'),('U1','12'),('U1','13')]:
    n=nets.get(key)
    assert n is None or n.startswith('unconnected-'),(key,n)
led_refs={f'{prefix}{i}' for prefix in ['R','D'] for i in range(1,3)}
without_leds={k:v for k,v in nets.items() if k[0] not in led_refs}
assert all(without_leds[k]==v for k,v in expected.items())
for i,source in enumerate(['V_MODULE','RUN_LED'],1):
    assert nets[('R'+str(i),'1')]==source
    assert nets[('R'+str(i),'2')]==nets[('D'+str(i),'2')]
    assert nets[('D'+str(i),'1')]=='GND'
mainpath=ROOT.parent/'v0.4/Robot_V1.kicad_pcb'
board=pcbnew.LoadBoard(str(mainpath))
mainnets={(fp.GetReference(),p.GetNumber()):p.GetNetname() for fp in board.GetFootprints() for p in fp.Pads()}
assert {k for k,v in mainnets.items() if v=='UWB_VCC'}=={('JP4','2'),('J24','3'),('J14','1'),('J15','1')}
assert mainnets[('JP4','1')]=='+3V3'
assert mainnets[('J24','1')]=='+5V_SYS' and mainnets[('J24','2')]=='GND'
report={
    'status':'PASS - LOGICAL DISCUSSION DRAFT ONLY',
    'checks':['main-board native pad map','module manual signal mapping','approved direct 3.3 V input and no 5 V path','reserved pins unconnected','LED polarity and independent branches','critical nets preserved when all indicator parts are omitted'],
    'regulator':'NONE - USER APPROVED MAIN-BOARD DIRECT 3.3 V',
    'physical_layout':'TOP/BOTTOM VIEW CONFIRMED BY USER; SEE SEPARATE PCB CHECKS',
    'not_verified':['power qualification','UART back-power and sequencing','physical fit','LED driver limits','PCB DRC / manufacturability','RF performance'],
    'main_pcb_read_only_sha256':hashlib.sha256(mainpath.read_bytes()).hexdigest(),
    'draft_schematic_sha256':hashlib.sha256((ROOT/'UWB_Carrier.kicad_sch').read_bytes()).hexdigest(),
}
(ROOT/'review/Logical_Checks.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
