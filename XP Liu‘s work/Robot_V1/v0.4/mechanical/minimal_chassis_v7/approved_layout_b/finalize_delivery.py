"""Package only a successfully verified centered layout. No printer access."""
from pathlib import Path
import json,zipfile,hashlib
P=Path(__file__).parent;L=P.parent/'assembly_trial_low'
v=json.loads((P/'interface_verification.json').read_text())
assert not v['unexpected_interferences'] and v['feature_errors']==0
assert v['pcb_and_battery_centerline_x_mm']==127
assert len(v['phone_exterior_grooves'])==4 and not any(row['through_hole'] for row in v['phone_exterior_grooves'])
poses=json.loads((P/'exported_occurrence_poses.json').read_text())
params=json.loads((P/'layout_parameters.json').read_text())
assert params['battery_frame_center_mm']==[127,108] and params['pcb_aft_translation_mm']==65
assert params['pcb_retention']['type'].startswith('Four integral side snap clips')
snap=json.loads((P/'pcb_snap_section_verification.json').read_text())
assert len(snap)==4 and all(row['obsolete_arm_area_mm2']<.001 for row in snap)
root_check=json.loads((P/'hook_root_layer_verification.json').read_text())
assert root_check['maximum_excess_area_mm2']<.005
pins=json.loads((L/'pin_schedule.json').read_text())
for r in pins:
    n=r['joint'];xyz=r['center_legacy_mm']
    if n.startswith('caster_'):xyz[1]+=51
    elif n.startswith('UWB_'):xyz[1]+=65
    elif n in ['power_0','power_1']:
        x,y=xyz[0]+127,xyz[1]+145
        xyz[0]=-(y-264);xyz[1]=108+(x-70.3)-145
    elif n in ['power_2','power_3']:xyz[0]-=62;xyz[1]-=54
    r['hole_diameter_mm']=2
(P/'pin_schedule.json').write_text(json.dumps(pins,indent=2))
routes=json.loads((P/'terminal_routing.json').read_text())
for row in routes:
    if not row.get('final_pcb_shift_mm'):
        row['min_mm'][1]+=5;row['max_mm'][1]+=5;row['final_pcb_shift_mm']=65
(P/'terminal_routing.json').write_text(json.dumps(routes,indent=2))
meta=json.loads((P/'revision_parameters.json').read_text())
meta['front_pcb_support']='Two integral8x8 mm sloped struts,25.7 degrees from vertical; rear two posts vertical'
meta['pcb_and_battery_centerline_x_mm']=127
meta['phone_straps']='Four exterior3 mm-high x1.2 mm-deep horizontal grooves atZ32 and58, wrapping rear and outer-side faces; no through slots'
meta['rear_camera_nominal_translation_from_LOW_mm']=[-5.8,10,-6]
(P/'revision_parameters.json').write_text(json.dumps(meta,indent=2))
notes=(P/'README.txt').read_text()
a=notes.index('Main PCB ');b=notes.index('\nTERMINAL ROUTING')
notes=notes[:a]+'''Main PCB and battery both stay centeredX127, as requested.
Main PCB orientation is unchanged, undersideZ52. PCB moves65 mm aft.
Substrate:X57..197,Y159..279. Two front8x8 mm supports slope from
(43,175,3)/(211,175,3) to(61,163,48)/(193,163,48), then rise to52.
The slope is25.7 degrees from vertical. Two rear columns remain straight.
All four seats now have integral side snap clips. PCB mounting screws and ties
are not required; obsolete support bores and floor tie returns are absent.
The seats carry the board weight. Each existing tall post has one compact,
6 mm-wide top hook with0.6 mm edge overlap and a45-degree insertion ramp.
No separate spring arms or release ears are present. The existing8x8 mm posts
flex laterally during insertion. Hook tops areZ55.9; the seat-to-lip gap is
1.7 mm for a nominal1.6 mm PCB, with0.3 mm lateral clearance per edge.
Four joined solid transitions run from the original post atZ44 toZ48, with
full-width bearing collars atZ48..50. Maximum edge growth is2 mm over4 mm rise.
The front/rear locator feet also have joined underside slopes fromZ44 to48.5.
To remove the PCB, gently spread the post tops and lift one edge at a time.
Whole-post flex, insertion force and retention require a physical PLA trial.
Battery frame rotates90 degrees in the floor plane, center(127,108).
Converter metal center(127,210), under main PCB. Its mount remains removable.
Caster shifts51 mm aft: nominal contact(127,260).
UWB supports and boards shift65 mm aft; antenna top remains80.5.
Rear camera is centered, shifted10 mm aft and6 mm lower than LOW.
Its header reserve passes below the main board; actual plug size is unmeasured.
Phone shoes retain their width adjustment and tall backrests. Vertical strap
cuts, matching floor returns and horizontal through-holes are removed. Each
backrest has two exterior horizontal grooves atZ32..35 and58..61. Grooves are
3 mm high and1.2 mm deep, wrap the rear and outward-side faces, and leave2.8 mm
of rear-wall thickness. The lower shoulders prevent the strap sliding downward.
Front sensors, wheel/motor locations and all four Tag rail sections stay fixed.
The battery enters part of the conservative ESP32 antenna RF reserve. This is
reported separately from physical collisions; RF performance requires testing.
''' + notes[b:]
notes=notes.split('\nREPRODUCIBLE NATIVE BUILD')[0]
notes += '\nREPRODUCIBLE NATIVE BUILD\nRun fusion_layout_b.py, then fusion_center_and_phone.py, then\nfusion_rebuild_final_base.py in the reopened M07B document. The final rebuild\nuses final_base_geometry.py to replace the entire intermediate base with fresh\nfeatures, including four compact post-top hooks. Export/reopen checks follow.\nconstruction_checkpoint_pre_center_battery.f3d and history_separate_spring_clips\nare historical, not for printing.\n'
(P/'README.txt').write_text(notes)
sensor_rows=[r for r in poses if r['name'].startswith(('REF_TOF_','REF_CAMERA_','REF_UWB_','REF_TAG_'))]
(P/'sensor_extrinsics.json').write_text(json.dumps(dict(status='Nominal CAD component poses and bounds; not optical or RF calibration',coordinate_system='Native mm, shell frontY5, lateral centerX127, floor undersideZ0',components=sensor_rows),indent=2))
(P/'support_layout_review.json').write_text(json.dumps(dict(coordinates='Shell front center; y rearward; mm',contact_triangle=[[-86,119],[86,119],[0,255]],battery_envelope_center=[0,103.3],status='Nominal wheel hub and caster geometry; actual center of mass unknown; dynamic stability not certified'),indent=2))
with zipfile.ZipFile(P/'M07B_PRINT_PARTS_STL.zip','w',zipfile.ZIP_DEFLATED) as z:
    for q in sorted((P/'stl_print_oriented').glob('*.stl')):z.write(q,'stl_print_oriented/'+q.name)
    for name in ['README.txt','pin_schedule.json','layout_parameters.json']:z.write(P/name,name)
status=dict(native_archive='ECE445_M07B_central_battery.f3d',step='ECE445_M07B_central_battery.step',printed_parts=13,unexpected_interferences=0,expected_sensor_press_fit_overlaps=len(v['expected_experimental_sensor_interferences']),rf_proximity_review_items=len(v['rf_proximity_review']),native_tested_body_pairs=v['native_body_pairs'],pcb_and_battery_centered=True,pcb_side_snap_clips=4,pcb_joined_underside_supports=4,phone_exterior_grooves=4,phone_through_strap_holes=0,printer_actions='None',slicing='Not performed for this design revision',limits=params['limits']+['New PLA PCB snap fit/retention needs physical trial'])
(P/'delivery_status.json').write_text(json.dumps(status,indent=2))
print(json.dumps(status,indent=2))
