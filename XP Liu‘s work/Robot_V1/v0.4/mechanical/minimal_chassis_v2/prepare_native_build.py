"""Generate M02 from our clean M01B sketch recipe, never legacy solids."""
from pathlib import Path
HERE=Path(__file__).parent
PREV=HERE.parent/'minimal_chassis_v1'
s=(PREV/'fusion_build_clean.py').read_text()
s=s.replace('minimal_chassis_v1\'', 'minimal_chassis_v2\'')
s=s.replace('M01B','M02').replace('ECE445_M02_clean_chassis','ECE445_M02_complete_chassis')
s=s.replace("str(OUT/'sources/FIT0450_official/FIT0450.STEP')", "str(OUT.parent/'minimal_chassis_v1/sources/FIT0450_official/FIT0450.STEP')")
s=s.replace("('phone_back_h',35", "('phone_seat_z',18,'Provisional camera elevation; small replaceable jaw'),('tag_front_z',36,'Front rail bottom0.25, carrier bottom1.75'),('tag_large_z',58,'Large rail bottom3.5'),('phone_back_h',35")
s=s.replace("rect(co,'Padded phone saddle',x,-119,28,30,3,3)","rect(co,'Padded phone saddle',x,-119,28,29,3,'phone_seat_z-3 mm')")
s=s.replace("28,4,6,'phone_back_h'", "28,4,'phone_seat_z','phone_back_h'")
s=s.replace("28,3,6,6)", "28,3,'phone_seat_z',6)")
s=s.replace("3,'phone_gap',6,10)", "3,'phone_gap','phone_seat_z',10)")
s=s.replace("rect(co,'Phone strap access',xx,-109,3,10,3,3,'cut')", "rect(co,'Phone strap access',xx,-109,3,10,3,'phone_seat_z-3 mm','cut')")
# A known saddle needs positive lateral location as well as tie preload.
s=s.replace("log('Motor and caster parts')", """for x in [-29,29]:
            rect(co,'Caster underside locating tongue',x-2,113,4,6,0.3,2.7)
        log('Motor and caster parts')""")
s=s.replace("        # Keep the complete purchased reference assembly", (HERE/'frame_and_interfaces.txt').read_text()+"\n        # Keep the complete purchased reference assembly")
s=s.replace("def run():", (HERE/'native_extra_helpers.txt').read_text()+"\ndef run():")
s=s.replace("'INTERFACE REVIEW - not production release'", "'CAD COMPLETE - physical fit and printer review required'")
s=s.replace("i.setDistanceExtent(False,val(depth));ex=", "i.setDistanceExtent(False,val(depth))\n    if op=='cut':i.participantBodies=list(co.bRepBodies)\n    ex=")
s=s.replace("inp.setSymmetricExtent(val(length),True)", "inp.setSymmetricExtent(val(length),True);inp.participantBodies=list(co.bRepBodies)")
s=s.replace("rect(base,label+' end datum',x,y+h,w,2,'floor_t',4)", "rect(base,label+' end datum',x-2,y+h,w+4,2,'floor_t',4)")
s=s.replace('for y in [32,144]:','for y in [20,132]:')
s=s.replace('for x in [-66,66]:','for x in [-58,74]:')
s=s.replace("('Battery',-53,-66,43,84),('Converter',16,-59,39,70)","('Battery',-53,-72,43,84),('Converter',16,-81,39,70)")
s=s.replace("ADJUSTABLE_INTERFACES.txt", "README.txt")
s=s.replace("'sources/FIT0450_from_Fusion.stl'", "'sources/FIT0450_from_Fusion.stl'")
# Keep printing meshes and neutral model independent of viewport rendering.
s=s.replace("log('SUCCESS');", """D.exportManager.execute(D.exportManager.createSTEPExportOptions(str(OUT/'ECE445_M02_complete_chassis.step'),ROOT))
        motoropt=D.exportManager.createSTLExportOptions(references[0].component,str(OUT/'FIT0450_local_reference.stl'));motoropt.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(motoropt)
        (OUT/'motor_poses.json').write_text(json.dumps([{'name':o.component.name,'transform':o.transform2.asArray()} for o in references],indent=2))
        log('SUCCESS');""")
(HERE/'fusion_build_complete.py').write_text(s)
compile(s,'fusion_build_complete.py','exec')
print('Generated and syntax-checked native M02 build script.')
