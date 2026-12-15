"""Read exported Gerbers independently and check the default stencil variant."""
from pathlib import Path
import sys,json,hashlib,zipfile,warnings
R=Path(__file__).resolve().parents[1]/'v0.4';sys.path.insert(0,str(R.parents[1]/'tmp/v04-research/python-libs'))
from gerbonara import LayerStack,GerberFile
with warnings.catch_warnings(record=True) as ws:
    warnings.simplefilter('always');s=LayerStack.open(R/'manufacturing_PROTO2')
    paste=GerberFile.open(R/'stencil_default/Robot_V1-F_Paste.gbr')
    (R/'review/Gerber_Top.svg').write_text(str(s.to_pretty_svg()),encoding='utf-8')
dnp=json.loads((R/'stencil_default/Variant.json').read_text())['omitted_DNP_references']
paste_refs={r for o in paste.objects for r in o.attrs.get('.C',())}
assert not paste_refs.intersection(dnp),paste_refs.intersection(dnp)
assert not paste_refs.intersection(['PS1','PS2'])
layers=[str(k) for k in s.graphic_layers];cu=sum(k[1]=='copper' for k in s.graphic_layers)
assert cu==4
pth=len(s.drill_pth.objects);npth=len(s.drill_npth.objects);assert pth==421 and npth==6
# SBM1040: replace 26 battery thermal vias with 32 verified stitches. Net +6 holes.
slots=[o for o in s.drill_pth.objects if type(o).__name__=='Line']
assert len(slots)==7, len(slots)
cap_slots=[o for o in slots if abs(((o.x2-o.x1)**2+(o.y2-o.y1)**2)**.5-1.0)<.001 and abs(o.aperture.diameter-.8)<.001]
assert len(cap_slots)==3
result={'status':'PASS - CAP-UNIVERSAL / SBM1040 / shared UWB jumper / PAD-FIT4','copper_layers':cu,'graphic_layers':layers,'plated_holes_including_slots':pth,'plated_slots':len(slots),'capacitor_slots_0p8_by_1p8_mm':len(cap_slots),'nonplated_holes':npth,'outline_centerline_mm':[140,120],'default_stencil_aperture_objects':len(paste.objects),'DNP_apertures_found':0,'power_module_paste_apertures':0,'power_module_assembly':'Hand-solder after reflow','reader':'gerbonara','parser_notes':sorted(set(str(w.message).split(':')[-1].strip() for w in ws)),'native_pcb_sha256':hashlib.sha256((R/'Robot_V1.kicad_pcb').read_bytes()).hexdigest(),'physical_fit_status':'Module fit confirmed; user reports capacitor D6/P2.5mm, universal lands provided; capacitor series and powered qualification pending'}
(R/'review/Gerber_Checks.json').write_text(json.dumps(result,indent=2)+'\n')
notes=f'''Team 55 Robot V1 v0.4 PROTO2 / CAP-UNIVERSAL / SBM1040 / PAD-FIT4 / 2026-10-22

The user confirmed module dimensions and PCB pad/voltage mapping using the
printed coupons and supplied a fit photo. PAD-FIT4 corrects the mirrored STL
coordinate conversion; PCB module pad coordinates are unchanged. Corrected
coupons are in mechanical/pad_fit4_thin/. PAD-FIT3 meshes are superseded.
The module footprints remain photo-derived, not factory dimensional drawings.
There are no module locating pegs or support holes. RESET moved below BOOT;
77 value/model labels remain. JP4 selects main 3.3V for both UWB headers;
J24 provides 5V/GND/UWB_VCC for a future regulator. UART is not isolated.
Remove JP4 before external regulation; never fit a shunt on J24. See
review/Functional_Verification.txt for simulation scope and unresolved limits.
D1 is SBM1040-13-F, POWERMITE3; pins 1+2=A, 3=K/heatsink. Its bottom pad
requires reflow with the four-window stencil. Do not substitute the old SSC54.
User confirmed USB-C, ESP32 and button specifications against v0.3.
C1/C8/C13 now use positive round holes and negative 0.8 x 1.8mm PLATED slots
for 2.5/3.5mm lead pitch. The 3D capacitors show the larger D8/P3.5 option.
The user's D6/P2.5mm 470uF/16V parts fit geometrically; exact series, ESR and
ripple capability are unknown. School availability was not confirmed.
Supply/UWB compatibility and thermal qualification remain open; see Engineering.
Extended review: review/preflight/Report.html and Bench_Test_Plan.txt in the full
project. Manufacturing checks pass; unconditional operational release is on hold.
No copper/drill/stencil geometry changed during this extended review.

Bare-board files only: 140 x 120mm, four copper layers, 1.6mm FR4,
1oz copper on ALL layers including inner layers, ENIG, green mask, white silk.
Order: F.Cu / In1.Cu / In2.Cu / B.Cu. Separate plated and nonplated drills.
{pth} plated holes including 7 slots (4 USB + 3 capacitor); {npth} nonplated holes.
All ordinary vias tented. No blind/buried/filled via-in-pad process required.
Confirm actual manufacturer stackup and view every layer before ordering.
No order was submitted. This is an engineering prototype, not a tested product.

Use the separate stencil_default top paste file for default camera-A assembly.
DNP apertures and PS1/PS2 module apertures are omitted. Hand-solder the modules
by their accessible edge lands after reflow. Bare boards retain DNP lands.
Consult BOM.csv, Engineering.txt and the full native project for harness
pinouts, UWB supply compatibility, power limits and bring-up qualification.
'''
(R/'manufacturing_PROTO2/Read_Before_Order.txt').write_text(notes)
with zipfile.ZipFile(R/'Team55_v0.4_PROTO2_Gerbers.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted((R/'manufacturing_PROTO2').iterdir()):z.write(p,p.name)
print(json.dumps(result,indent=2))
