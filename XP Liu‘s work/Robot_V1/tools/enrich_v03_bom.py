"""Attach sourcing and electrical requirements to the native schematic BOM."""
from pathlib import Path
import csv, json
ROOT=Path(__file__).resolve().parents[1]/'v0.3'
def enrich():
    path=ROOT/'BOM_PROTO1.csv';rows=list(csv.DictReader(path.open(encoding='utf-8-sig')))
    for r in rows:
        ref=r['Reference'];v=r['Value'];fp=r['Footprint'];mpn='TBD';maker='Supplier choice';url='';status='Selection required'
        note='PROTO1. No purchase or delivered-stock claim.'
        if ref.startswith('U'):
            mpn=v;maker='Texas Instruments';part=v.lower()
            names={'U1':'ap2112','U9':'esp32-s3-wroom-1','U2':'drv8874','U3':'drv8874','U4':'sn74lvc1g74','U5':'sn74lvc125a','U10':'tps3431','U11':'sn74lvc1g11','U12':'tlv803e','U13':'tpd2e2u06','U14':'tmux1511','U15':'tmux1511','U16':'tmux1511','U17':'tlv803e','U18':'sn74lvc1g08'}
            url='https://www.ti.com/lit/ds/symlink/'+names[ref]+'.pdf';status='MPN assigned; manufacturer pinout/package reviewed'
            if ref=='U1':maker='Diodes Incorporated';url='https://www.diodes.com/assets/Datasheets/AP2112.pdf';note+=' Stock-request model retained. 600mA rating is not an in-board thermal guarantee.'
            if ref=='U9':maker='Espressif';url='https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf';note+=' Stock-request N16 retained. Do not substitute N8R8; exposed pad needs reflow.'
            if ref in ['U2','U3']:note+=' PWP16 with exposed pad. Reflow required; 0.3mm drilled thermal vias outside solder land. Initial current limit about 1.49A; calibrate and measure temperatures.'
            if ref=='U10':note+=' Custom DRB0008A land pattern; reflow and stencil review required. 3D model is an approximate envelope.'
        elif ref=='D1':mpn='SSC54-E3/57T';maker='Vishay';url='https://www.vishay.com/docs/88885/ssc53l.pdf';status='MPN selected; SMC package checked';note+=' 40V / 5A vendor rating depends on thermal conditions. Validate forward loss and board temperature.'
        elif ref in ['D2','D3']:mpn='BAT54S,215';maker='Nexperia';url='https://www.nexperia.com/product/BAT54S';status='Candidate; confirm order suffix';note+=' Dual series Schottky in SOT-23. Verify package marking and series-diode orientation on receipt.'
        elif ref.startswith('Q'):mpn='2N7002MTF';maker='onsemi / legacy Fairchild';status='Stock-record MPN; original datasheet recheck required';note+=' Keep exact stock model. Confirm 1=G, 2=S, 3=D and adequate conduction at 3.3V gate. Do not equate every 2N7002 variant.'
        elif ref.startswith('SW'):mpn=v;maker='C&K / Littelfuse';status='Existing candidate; supplier drawing recheck required';note+=' Confirm SMT terminal layout, 4.3mm actuator and PTS645 suffix before purchase.'
        elif ref=='J21':mpn='USB4105-GF-A';maker='GCT';url='https://gct.co/files/drawings/usb4105.pdf';status='MPN candidate; footprint family assigned';note+=' Verify current mechanical drawing against USB4105 top-mount footprint and shell holes.'
        elif 'TerminalBlock' in fp:
            mpn='1715747' if '1x04' in fp else '1715721';maker='Phoenix Contact or dimensionally matching equivalent';status='Reference terminal selected; generic equivalent authorized';url='https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-mkds-15-2-508-1715721' if mpn=='1715721' else 'https://www.phoenixcontact.com/en-de/products/pcb-terminal-block-mkds-15-4-508-1715747';note+=' MKDS 1,5; 5.08mm pitch. Match body, leads, drill fit and current rating, not pitch alone. Use documented custom harness pin order.'
        elif ref.startswith(('J','JP')):mpn='Generic 2.54mm straight header';status='Generic header authorized';note+=' Match pin count in footprint, 0.64mm square posts and 1.0mm finished holes. Custom harness; square copper pad identifies pin 1.'
        elif ref.startswith('TP'):mpn='PCB copper feature';maker='PCB fabrication';status='No fitted component';note='Bare 2mm test pad; quantity is a PCB feature, not a purchased part.'
        elif ref.startswith('R'):mpn='TBD: 0805 / 1% / >=0.125W';note+=' Use value shown, 1% tolerance and >=0.125W. R22 and current-scaling resistors must not use unqualified 5% stock.'
        elif ref.startswith('C'):
            if '470u' in v:mpn='EEUFR1C471';maker='Panasonic';status='Candidate checked against FR catalogue';url='https://eu.industrial.panasonic.com/sites/default/pidseu/files/downloads/files/id_almiec_e.pdf';note+=' 470uF / 16V radial, D8mm, 11.5mm height, 3.5mm pitch; confirm exact lead-form suffix. Observe polarity.'
            else:mpn='TBD: 0805 MLCC / X7R / >=25V';note+=' Capacitance as shown; 10% or better, X7R, >=25V. Check effective capacitance under DC bias; C29 must retain >=10uF at 3.3V or revise footprint/part selection.'
        if r['Assembly']=='DNP':note='DO NOT POPULATE by default. '+note
        if ref in ['J22','J23']:note+=' Central camera port: 5V input modules with 3.3V UART only; pin 5 NC. Use custom cable, not a bare camera FFC. UART links remain DNP by default.'
        if ref in ['JP1','JP2','JP3']:note+=' Fit the header but DO NOT fit shunt caps by default. Camera power budget and UART sequencing must be qualified first.'
        r.update(Quantity=1,MPN=mpn,Manufacturer=maker,Selection_status=status,Source=url,Notes=note)
    fields=['Reference','Quantity','Assembly','Value','MPN','Manufacturer','Footprint','Selection_status','Notes','Source','Sheet']
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    (ROOT/'review/BOM_data.json').write_text(json.dumps({'date':'2026-10-08','status':'PROTO1','rows':rows,'fields':fields},indent=2)+'\n')
    assert len(rows)==len({r['Reference'] for r in rows})
    print(f'BOM enriched: {len(rows)} unique references; DNP and source status preserved')
if __name__=='__main__':enrich()
