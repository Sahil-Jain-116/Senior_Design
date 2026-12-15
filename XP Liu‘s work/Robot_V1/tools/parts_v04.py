"""Reconcile v0.4 assembly against the purchase update through 2026-10-20.

Quantities are for three robots. No purchase is made by this script.
"""
from pathlib import Path
import csv, collections, json, re
R=Path(__file__).resolve().parents[1]/'v0.4'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def write(p,rows):
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
old={r['Reference']:r for r in read(R.parent/'v0.3/BOM_PROTO1.csv')}
rows=read(R/'BOM.csv')
res={'100k':'RC0805FR-07100KL','22R':'RC0805FR-0722RL','2.2k':'RC0805FR-072K2L','4.7k':'RC0805FR-074K7L','5.1k':'ERJ-6ENF5101V'}
for r in rows:
    ref=r['Reference'];v=r['Value'];o=old.get(ref,{})
    r.update(Quantity=1,MPN=o.get('MPN',v),Source_status='Free stock: exact part/footprint qualification required',Notes='',Default_three=0 if r['Assembly']=='DNP' or ref.startswith('TP') else 3)
    if ref.startswith('R'):
        if v.split()[0]=='10k':
            r.update(MPN='10k 5% 0.25W axial DIN0207 P10.16',Notes='Free pickup; do not substitute a larger body without checking courtyard and lead pitch.')
        else:r.update(MPN=res[v.split()[0]],Source_status='Paid personal inventory',Notes='0805, 1%; enlarged hand-solder pads.')
    if ref.startswith('C'):
        if v.startswith('100n'):r.update(MPN='12065C104JAT2A',Notes='KYOCERA AVX; 100nF 50V X7R 5%, 1206; free pickup candidate, confirm stock.')
        elif v.startswith('22n'):r.update(MPN='C0805C223K5RECAUTO',Source_status='Paid school inventory',Notes='KEMET; actual 50V rating exceeds schematic 25V minimum; retain charge-pump capacitor.')
        elif v.startswith('47u'):r.update(MPN='GRM21BR61A476ME15K',Source_status='Paid personal inventory',Notes='Murata; effective capacitance at 3.3V requires qualification; see Engineering.txt.')
        elif v.startswith('10u'):r.update(MPN='GMC21X7R106K25NT',Source_status='Paid personal inventory' if r['Assembly']=='FIT' else 'DNP; no paid spare allocated',Notes='Only three purchased, all used by C34 across three robots. C40 requires a free compatible part before optional population.')
        elif v.startswith('4.7u'):r.update(MPN='TMK212AB7475KG-T',Source_status='Paid personal inventory',Notes='Taiyo Yuden; 25V X7R 0805; retain purchased reel/package suffix.')
        elif v.startswith('470u'):r.update(MPN='User-held 470uF 16V; exact series unknown / qualified equivalent',Source_status='User-held parts reported; quantity and electrical series unverified; school stock not confirmed',Notes='User verified P2.5mm using a PCB ruler; body approx D6mm. PTH slot fits P2.5mm with D6.3 body, or P3.5mm with D8 body. 0.8mm round/slot width, lead diameter <=0.6mm. Hand-solder with correct polarity. ESR/ripple and height remain unverified. EEUFR1C471 is a possible P3.5 alternative, not confirmed school stock. Need 9 for three boards; no new paid allocation.')
    if ref in ['U2','U3','U5','U12','U18']:r.update(MPN=v,Source_status='Paid school inventory')
    if ref=='D1':r.update(MPN='SBM1040-13-F',Source_status='Free school stock selected by user',Notes='ECE445_Fall2026.xlsx / Eshop SMD Inventory / B42:D42. Three needed. POWERMITE3, pins 1+2=A, 3=K/heatsink. Reflow bottom pad. 10A component rating is not a board thermal rating; see review/Diode_Qualification.txt. Paid SSC54 parts are spares.')
    if ref=='J21':r.update(MPN='USB4105-GF-A-060',Notes='User confirmed connector specification against v0.3 on 2026-10-22; footprint unchanged.')
    if ref in ['SW1','SW2']:r.update(MPN='PTS645SL43SMTR92LFS',Notes='User confirmed against v0.3 on 2026-10-22. 6x6mm body, 4.3mm height, four SMT legs; footprint unchanged.')
    if ref in ['U14','U15','U16']:r.update(MPN='TMUX1511PWR',Source_status='Paid personal inventory')
    if ref=='U13':r.update(MPN='TPD2E2U06DCKR-TP',Source_status='Paid personal inventory',Notes='TECH PUBLIC part, not TI original. Use verified SC70 IO1=1 IO2=2 GND=3 pinout.')
    if ref=='U9':r.update(MPN='ESP32-S3-WROOM-1-N16',Source_status='Free inventory recorded',Notes='User confirmed specification against v0.3 on 2026-10-22. Bare N16 module; do not substitute PSRAM variants without GPIO review.')
    if ref.startswith('Q'):r.update(MPN='2N7002MTF',Notes='SOT23 G=1 S=2 D=3. Need 15 total; prior free request listed 12, collect 3 additional.')
    if ref in ['PS1','PS2']:r.update(MPN={'PS1':'DFR0570','PS2':'DFR0753'}[ref],Source_status='Paid personal inventory',Notes='Direct-solder photo-derived lands; User confirmed module dimensions and PCB pad/voltage mapping; PAD-FIT4 fixes print handedness only. Red REV4.01 22x16mm; black CK1408 V2 24.5x20mm. No locating pegs; hand-solder after reflow, no paste aperture.')
    if ref in ['JP4','J24']:r.update(MPN='2.54mm pin header '+('1x02' if ref=='JP4' else '1x03'),Notes='Free pickup; three JP4 shunt caps also required. JP4 fitted for default main 3.3V; never fit a cap on J24. External regulator and UART isolation are future parts, not included.')
    if ref.startswith('TP'):r.update(MPN='Bare PCB test pad',Source_status='No purchased component',Notes='Included in reference counts, excluded from mounted-part count.')
write(R/'BOM.csv',rows)
used=collections.Counter(r['MPN'] for r in rows if r['Assembly']=='FIT' and not r['Reference'].startswith('TP'))
paid=[
 ('RC0805FR-072K87L',10,'personal','Removed VREF divider',0),
 ('RC0805FR-07100KL',60,'personal','Eight per default board; optional camera B adds one',None),
 ('RC0805FR-0722RL',10,'personal','USB series pair',None),
 ('RC0805FR-072K2L',10,'personal','I2C pullups',None),
 ('RC0805FR-074K7L',10,'personal','Driver regulation resistor pair',None),
 ('RC0805FR-078K2L',10,'personal','Not used',0),
 ('RC0805FR-0747KL',10,'personal','Not used',0),
 ('RC0805FR-0749K9L',10,'personal','Not used',0),
 ('ERJ-6ENF5101V',10,'personal','USB CC resistors',None),
 ('TMK212AB7475KG-T',10,'personal','Purchased tape suffix retained',None),
 ('GMC21X7R106K25NT',3,'personal','All allocated to camera A C34; C40 DNP',None),
 ('GRM21BR61A476ME15K',5,'personal','C29',None),
 ('TMUX1511PWR',10,'personal','Default 6; three optional U16 would bring total to 9',None),
 ('TPD2E2U06DCKR-TP',5,'personal','TECH PUBLIC USB protection',None),
 ('DFR0570',3,'personal','One on each main board',None),
 ('DFR0753',3,'personal','One on each main board',None),
 ('DFR0946',3,'personal','One offboard 6V module per chassis',3),
 ('MAUWBM',6,'personal','Two offboard UWB per robot',6),
 ('MCW32CESP',3,'personal','One independent ESP32-CAM per robot; no paid camera B',3),
 ('Adafruit 5396',5,'personal','Mix with one existing Pololu 3692; harness by signal name',5),
 ('DRV8874PWPR',6,'school','Both onboard drivers retained',None),
 ('TLV803EA30DBZR',6,'school','One reset supervisor retained per board',None),
 ('SN74LVC1G08DBVR',3,'school','Reset-qualified RUN gate',None),
 ('SN74LVC125APWR',3,'school','Encoder level buffer',None),
 ('SSC54-E3/57T',3,'school','Not fitted: replaced by free SBM1040-13-F; retain all three as spares',None),
 ('C0805C223K5RECAUTO',10,'school','Driver charge-pump capacitors',None),
 ('SN74LVC1G11DCKR',3,'school','External watchdog qualification removed',0),
 ('SN74LVC1G74DCUR',3,'school','Fault latch removed',0),
 ('FIT0450',6,'school','Two motors/encoders per chassis',6),
 ('Pololu 4035 carrier',2,'existing paid','Keep as bench spares; no external driver conversion',0),
]
inv=[]
for mpn,qty,source,note,override in paid:
    n=used[mpn]*3 if override is None else override
    assert n<=qty,(mpn,n,qty)
    inv.append(dict(MPN=mpn,Paid_available=qty,Used_default_three=n,Remaining=qty-n,Source=source,Notes=note))
write(R/'Inventory_Reconciliation.csv',inv)
added=set(r['Reference'] for r in rows)-set(old)
removed=set(old)-set(r['Reference'] for r in rows)
write(R/'Removed_Components.csv',[dict(Reference=r,Old_value=old[r]['Value'],Old_assembly=old[r]['Assembly']) for r in sorted(removed)])
def metrics(rs):
    return dict(references=len(rs),testpads=sum(r['Reference'].startswith('TP') for r in rs),
                fitted_references=sum(r['Assembly']=='FIT' for r in rs),
                fitted_physical_items=sum(r['Assembly']=='FIT' and not r['Reference'].startswith('TP') for r in rs),
                resistors=sum(r['Reference'].startswith('R') for r in rs),
                capacitors=sum(r['Reference'].startswith('C') for r in rs),
                resistor_values=sorted(set(r['Value'].split()[0] for r in rs if r['Reference'].startswith('R'))),
                capacitor_values=sorted(set(r['Value'].split()[0] for r in rs if r['Reference'].startswith('C'))))
(R/'review/Reduction.json').write_text(json.dumps({'v0.3':metrics(list(old.values())),'v0.4':metrics(rows),'removed_references':sorted(removed),'added_references':sorted(added)},indent=2)+'\n')
gpio=read(R.parent/'v0.3/GPIO.csv')
for r in gpio:
    if r['GPIO'] in ['2','5','6','37']:r.update(Signal='UNUSED_GPIO'+r['GPIO'],Direction='Unused',Notes='v0.4: ARM/current telemetry/external watchdog removed; pin left unconnected.')
    if r['GPIO']=='1':r['Notes']='Default LOW via R3; fresh START required after boot/reset/fault/STOP. Firmware implementation required.'
    if r['GPIO']=='4':r['Notes']='Battery divider loaded gain 0.2; calibrate ADC; sample only while RESET_OK high.'
write(R/'GPIO.csv',gpio)
print(json.dumps({'v0.3':metrics(list(old.values())),'v0.4':metrics(rows),'paid_inventory_rows':len(inv)},indent=2))
