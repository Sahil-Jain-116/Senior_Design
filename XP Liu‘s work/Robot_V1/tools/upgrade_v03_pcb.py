"""One-time, reviewed source migration for the v0.3 PCB draft.

Edits the protected schematic generator, never vendor evidence or the v0.2 PCB.
Run build_v03.py separately; its manifest guard must pass before regeneration.
"""
from pathlib import Path

p = Path(__file__).with_name('build_v03.py')
s = p.read_text(encoding='utf-8')
assert '# PCB power-domain corrections' not in s, 'Migration already applied'
s = s.replace("e.specs[('D1',1)]['value']='SS54 / vendor MPN TBD'", "e.specs[('D1',1)]['value']='SSC54-E3/57T'")
insert = '''# PCB power-domain corrections, 2026-10-08. Original simulations remain historical.
custom('TMUX1511PW',[(1,'SEL1','input',-12,16,0),(2,'S1','passive',-12,12,0),(3,'D1','passive',12,12,180),(4,'SEL2','input',-12,6,0),(5,'S2','passive',-12,2,0),(6,'D2','passive',12,2,180),(7,'GND','power_in',0,-20,90),(8,'D3','passive',12,-8,180),(9,'S3','passive',-12,-8,0),(10,'SEL3','input',-12,-4,0),(11,'D4','passive',12,-18,180),(12,'S4','passive',-12,-18,0),(13,'SEL4','input',-12,-14,0),(14,'VDD','power_in',0,20,270)],10,18)
def mux(ref,supply,enable,pairs):
    ns={7:'GND',14:supply}
    for sel,src,dst,pair in zip([1,4,10,13],[2,5,9,12],[3,6,8,11],pairs):
        ns[sel]=enable if pair else 'GND'
        ns[src],ns[dst]=pair if pair else ('GND','GND')
    add(ref,'Robot_V1:TMUX1511PW','TMUX1511PWR','Package_SO:TSSOP-14_4.4x5mm_P0.65mm',ns)
for ref,pin in [('R22',2),('R23',1),('C22',1)]:net(ref,pin,'VBAT_RAW')
e.specs[('R23',1)]['value']='49.9k 1%'
for ref,side in [('R26','L'),('R27','R')]:
    net(ref,2,'CURRENT_'+side+'_FILTER');e.specs[(ref,1)]['value']='10k 1%'
for ref in ['R5','R7']:e.specs[(ref,1)]['value']='2.87k 1%'
mux('U14','+3V3_MCU','RESET_OK',[('VBAT_RAW','VBAT_SENSE'),('CURRENT_L_FILTER','CURRENT_L_ADC'),('CURRENT_R_FILTER','CURRENT_R_ADC'),None])
capacitor('C35','100n','+3V3_MCU')
for ref,value,a in [('R46','100k','RESET_OK'),('R47','100k 1%','VBAT_SENSE'),('R48','10k 1%','CURRENT_L_FILTER'),('R49','10k 1%','CURRENT_R_FILTER'),('R50','100k 1%','CURRENT_L_ADC'),('R51','100k 1%','CURRENT_R_ADC')]:resistor(ref,value,a,'GND')
for ref,base in [('J14','UWB_A'),('J15','UWB_B')]:
    net(ref,3,base+'_TX_PORT');net(ref,4,base+'_RX_PORT')
mux('U15','+3V3_PER','IO_READY',[(n,n+'_PORT') for n in ['UWB_A_TX','UWB_A_RX','UWB_B_TX','UWB_B_RX']])
capacitor('C36','100n','+3V3_PER')
for ref in ['J17','J18']:
    net(ref,4,'I2C_SCL_PORT');net(ref,5,'I2C_SDA_PORT')
net('J8',3,'I2C_SDA_PORT');net('J8',4,'I2C_SCL_PORT')
# Remove the PER pullup path into MCU GPIO through the ToF shutdown controls.
for ref in ['R18','R19']:net(ref,1,'+3V3_MCU')
net('J20',2,'DEBUG_TX_PORT');net('J20',3,'DEBUG_RX_PORT')
mux('U16','+3V3_PER','IO_READY',[('I2C_SDA','I2C_SDA_PORT'),('I2C_SCL','I2C_SCL_PORT'),('UART0_TX_DEBUG_OR_CAM','DEBUG_TX_PORT'),('UART0_RX_DEBUG_OR_CAM','DEBUG_RX_PORT')])
capacitor('C37','100n','+3V3_PER')
add('U17','Robot_V1:TLV803EA30DBZ','TLV803EA30DBZR','Package_TO_SOT_SMD:SOT-23',{1:'GND',2:'PER_RESET_N',3:'+3V3_PER'})
capacitor('C38','100n','+3V3_PER')
add('U18','74xGxx:74LVC1G08','SN74LVC1G08DBVR','Package_TO_SOT_SMD:SOT-23-5',{1:'RESET_OK',2:'PER_RESET_N',3:'GND',4:'IO_READY',5:'+3V3_MCU'})
capacitor('C39','100n','+3V3_MCU')
resistor('R52','10k','+3V3_PER','PER_RESET_N');resistor('R53','100k','PER_RESET_N','GND');resistor('R54','47k','IO_READY','GND')
resistor('R55','10k','+3V3_PER','I2C_SDA_PORT');resistor('R56','10k','+3V3_PER','I2C_SCL_PORT')
for ref,n in [('TP7','+3V3_MCU'),('TP8','RESET_OK'),('TP9','IO_READY'),('TP10','VBAT_SENSE'),('TP11','CURRENT_L_ADC'),('TP12','CURRENT_R_ADC')]:
    add(ref,'Connector:TestPoint',n,'TestPoint:TestPoint_Pad_D2.0mm',{1:n})

'''
s=s.replace('# Presentation symbols are twice the original size.',insert+'# Presentation symbols are twice the original size.')
s=s.replace('D1 footprint retained provisionally; confirm exact diode and dissipation.','D1: Vishay SSC54-E3/57T, SMC. Validate dissipation under actual load.')
s=s.replace('Initial current limit ~1.46A: VREF=1.65V, RIPROPI=2.49k. Validate startup/stall.','Initial current limit ~1.47A including ADC divider loading. Validate startup/stall.')
s=s.replace('Verify motor-only power cannot back-power MCU through the ADC clamps.','U14 isolates ADCs until RESET_OK; new scaling and off-state tests required.')
s=s.replace('Divider senses protected BAT_SW; 100k must be 1%. This is not a battery cutoff.','Divider: 100k / (49.9k || 100k), approximately 0.24975. Not a battery cutoff.')
s=s.replace('All camera parts shown here are DNP for the phone-video baseline.','Camera is DNP. Power-sequence isolation is required before fitting UART links.')
extra = '''p=e.Page('V03_07_ADC_Isolation','11 - ADC powered-off isolation')
p.text('POWERED-OFF ADC ISOLATION / TMUX1511',12,12,2.3)
places(p,[('U14',161,112),('C35',215,40),('R46',40,46),('R47',262,68),('R48',65,116),('R49',65,180),('R50',262,120),('R51',262,176),('TP7',35,210),('TP8',80,210),('TP10',223,210),('TP11',265,210),('TP12',307,210)])
p.text('SEL follows supervised RESET_OK. All input nodes must remain below 3.6V with VDD off.\\nCurrent paths: 10k series / 10k shunt / 100k output bleed. Calibrate altered ADC scaling.\\n100k output bleeds bound 2uA switch leakage to 0.2V; validate real rail ramps on the bench.',12,240,1.4)
p=e.Page('V03_07B_UART_Isolation','12 - UWB powered-off isolation')
p.text('DUAL UWB / POWER-DOMAIN ISOLATION',12,12,2.3)
places(p,[('U15',160,110),('C36',230,40)])
p.text('U15 is powered from PER; IO_READY requires both rail supervisors.\\nAll four UART paths disconnect when either domain is not ready.\\nExternal modules must use board PER power and 3.3V logic; no 5V UART.\\nReset outputs use open-drain NMOS and do not source the remote rail.',20,218,1.5)
p=e.Page('V03_07C_IO_Isolation','13 - I2C/debug isolation and rail qualification')
p.text('I2C + DEBUG ISOLATION / BOTH RAILS REQUIRED',12,12,2.3)
places(p,[('U16',231,113),('C37',288,35),('U17',55,50),('C38',102,44),('R52',25,112),('R53',64,112),('U18',114,168),('C39',157,208),('R54',174,155),('R55',278,113),('R56',303,148),('TP9',187,205)])
p.text('IO_READY = RESET_OK AND PER_RESET_N. Supervisor thresholds nominal 3.08V.\\nDebug UART now requires MCU and PER supplies. J20 RESET/BOOT are open-drain controls only.\\nI2C pullups: MCU 2.2k, PER 10k plus carrier pullups. Start at 100kHz; measure rise time.',12,240,1.4)

'''
s=s.replace('expected=set(e.specs)-set(e.placements)',extra+'expected=set(e.specs)-set(e.placements)')
s=s.replace('x=20 if i<5 else 219;y=73+(i%5)*33','x=20 if i<7 else 219;y=65+(i%7)*25')
s=s.replace('(size 178 19)','(size 178 16)').replace('{y+20.27}','{y+17.27}')
s=s.replace('Ten functional sheets; enlarged symbols, pins and text.','Thirteen functional sheets; power-domain isolation and PCB draft.')
s=s.replace('Engineering draft. Bench validation and PCB layout remain required.','DRAFT - Not for fabrication. See PCB review and release gates.')
s=s.replace('2026-10-05','2026-10-08')
# The generator must preserve the reviewed PCB project settings on regeneration.
s=s.replace("project=json.loads((BASE/'Robot_V1.kicad_pro').read_text())", "project=json.loads((OUT/'Robot_V1.kicad_pro').read_text())")
p.write_text(s,encoding='utf-8')
print('Updated generator; run its manifest-protected build separately.')
