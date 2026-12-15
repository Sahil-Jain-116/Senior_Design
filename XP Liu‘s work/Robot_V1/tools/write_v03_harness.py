"""Export explicit board-to-module wiring, including intentional NC pins."""
from pathlib import Path
import csv, xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]/'v0.3'
xml=ET.parse(ROOT/'review/Netlist.xml')
nets={(p.get('ref'),p.get('pin')):n.get('name') for n in xml.findall('./nets/net') for p in n.findall('node')}
counts={'J1':2,'J2':2,'J3':4,'J4':4,'J19':4,'J8':4,'J9':2,'J10':2,'J11':2,'J12':4,'J13':4,'J14':6,'J15':6,'J17':7,'J18':7,'J20':5,'J22':5,'J23':5,'JP1':2,'JP2':2,'JP3':6}
rows=[]
for ref,count in counts.items():
    for pin in range(1,count+1):
        net=nets.get((ref,str(pin)),'NC');remote='Custom harness';note='Power off before connection; read numbering from PCB top, not mating face.';source='Connections.csv and native schematic'
        if net.startswith('unconnected-'):net='NC'
        if ref=='J1':remote={1:'External F970 fused positive',2:'Battery negative / system ground'}[pin];note+=' External fuse must be upstream; verify plate polarity/current rating.'
        elif ref=='J2':remote='External master switch contact '+str(pin);note+=' Switch must be DC load-rated.'
        elif ref in ['J3','J4','J19']:remote={1:'Converter IN+',2:'Converter IN-',3:'Converter OUT+',4:'Converter OUT-'}[pin];note+=' Custom interface. Set output to '+{'J3':'6.0 V','J4':'5.0 V','J19':'3.3 V'}[ref]+' before connection. Never put BAT_SW on pin 3.'
        elif ref in ['J9','J10']:remote='Motor terminal '+str(pin);note+=' Confirm direction; twist pair.'
        elif ref=='J11':remote='Normally closed E-stop dry contact '+str(pin);note+=' Open disables latch; no external voltage. Logical stop, not battery disconnect.'
        elif ref in ['J12','J13']:remote={1:'FIT0450 encoder supply, vendor pin 6',2:'Encoder ground, vendor pin 5',3:'Encoder A, vendor pin 3',4:'Encoder B, vendor pin 4'}[pin];source='https://wiki.dfrobot.com/fit0450/';note+=' Vendor revision ambiguity: confirm actual harness continuity/output type. Pullups DNP unless required.'
        elif ref in ['J14','J15']:remote={1:'MaUWB pins 1/2: 3V3',2:'MaUWB pins 7/8/16: GND',3:'MaUWB pin 15: UART1 RX',4:'MaUWB pin 14: UART1 TX',5:'MaUWB pin 11: RESET/WAKEUP',6:'NC; leave open'}[pin];source='Robot_V1/procurement/sources/MaUWB_manual.pdf';note+=' Custom adapter; 3.3V only. Add local 100uF + 100nF. Check reset timing.'
        elif ref in ['J17','J18']:remote={1:'Pololu VDD: DO NOT CONNECT',2:'Pololu VIN',3:'Pololu GND',4:'Pololu SCL',5:'Pololu SDA',6:'Pololu XSHUT',7:'Pololu GPIO: DO NOT CONNECT'}[pin];source='https://www.pololu.com/product/3692';note+=' XSHUT open-drain only. VIN=3.3V PER. Start I2C at 100kHz; assign addresses individually.'
        elif ref=='J8':remote={1:'External I2C 3.3V supply',2:'External ground',3:'External SDA',4:'External SCL'}[pin];note+=' Board-powered 3.3V module; check pullups and bus capacitance.'
        elif ref=='J20':remote={1:'Debug adapter GND',2:'Debug adapter RX',3:'Debug adapter TX',4:'Open-drain RESET_N control',5:'Open-drain BOOT control'}[pin];note+=' MCU and PER power required. 3.3V UART only; never drive reset/boot high. Not simultaneous with camera UART.'
        elif ref in ['J22','J23']:remote={1:'Independent camera module 5V input',2:'Camera GND',3:'Camera RX (3.3V logic)',4:'Camera TX (3.3V logic)',5:'NC; leave open'}[pin];note+=' Fitted central header. Module may be located anywhere on chassis. JP1 enables camera A power; JP2 enables B. Qualify combined load. Not a bare-sensor FFC interface. R44/R45 DNP by default.'
        elif ref in ['JP1','JP2']:remote='Removable camera power shunt';note+=' Header fitted; shunt absent by default. Qualify 5V module current and polarity before installing. Do not backfeed from an externally powered camera.'
        elif ref=='JP3':remote={1:'Camera A RX',2:'Camera A TX',3:'MCU TX through U16 and optional R44',4:'MCU RX through U16 and optional R45',5:'Camera B RX',6:'Camera B TX'}[pin];note+=' Header fitted; shunts absent. A: bridge 1-3 and 2-4; B: bridge 3-5 and 4-6. Both shunts on SAME side. Power off before changes. R44/R45 DNP pending camera-side sequencing review. Disconnect J20 external UART.'
        rows.append([ref,pin,net,remote,note,source])
with (ROOT/'review/Harness_Pinout.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Board_connector','Board_pin','Net','Remote_connection','Notes','Source']);w.writerows(rows)
with (ROOT/'review/Test_Points.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Reference','Net']);w.writerows((f'TP{i}',nets[f'TP{i}','1']) for i in range(1,13))
print(f'{len(rows)} harness pins and 12 test points exported')
