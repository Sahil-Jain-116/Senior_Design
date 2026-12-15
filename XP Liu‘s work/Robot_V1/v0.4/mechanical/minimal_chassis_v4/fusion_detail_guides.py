"""Show sensor retention routes and distinguish non-printed straps from caps."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    exec((OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();D=f.Design.cast(APP.activeProduct);ROOT=D.rootComponent
    names={o.component.name for o in ROOT.occurrences}
    if 'REF_STRAP_sensor_routes_only' not in names:
        co=comp('REF_STRAP_sensor_routes_only')
        routes=[]
        for x in [-42.96,-22.64,22.64,42.96]:routes.append((x,-143.7,-131.7,35.24,1.5))
        for x in [-8,8]:
            routes.append((x,-143.7,-131.7,53.3,2))
            routes.append((x,152.5,158.5,53.3,2))
        for x,y1,y2,top,w in routes:
            # Separate loops are reference bodies in one component.
            for yy in [y1,y2]:rect(co,'Sensor retention leg',x-w/2,yy-.35,w,.7,-.8,top+1.15,'new')
            for zz in [-.8,top-.35]:rect(co,'Sensor retention return',x-w/2,y1-.35,w,y2-y1+.7,zz,.7,'new')
        co.description='Visual soft-band/tie routes only. Conform to received PCB; do not print. Excluded from rigid interference checks.'
    color_report=[]
    seed=next(o.component.bRepBodies.item(0).appearance for o in ROOT.occurrences if o.component.name=='01_BASE_flat_integral')
    for label,rgb,prefixes in [('Printed motor caps',(235,135,55),('07_MOTOR_',)),('Soft retention guides',(210,65,50),('REF_STRAP_',)),('Sensor board outlines',(45,125,85),('REF_CAMERA_','REF_TOF_'))]:
        ap=D.appearances.itemByName('M04 '+label)
        if not ap:ap=D.appearances.addByCopy(seed,'M04 '+label)
        cp=c.ColorProperty.cast(ap.appearanceProperties.itemById('opaque_albedo'))
        if not cp:
            cp=next((c.ColorProperty.cast(v) for v in ap.appearanceProperties if c.ColorProperty.cast(v)),None)
        if cp:
            cp.value=c.Color.create(*rgb,255)
            for o in ROOT.occurrences:
                if o.component.name.startswith(prefixes):
                    for b in o.component.bRepBodies:b.appearance=ap
            color_report.append(label)
    (OUT/'display_guide.json').write_text(json.dumps({'colored_groups':color_report,'red':'Non-printed straps, not used on motors','orange':'Printed motor covers'},indent=2))
    APP.activeViewport.fit();APP.activeViewport.refresh();adsk.doEvents();print('Sensor retention guides added; caps and non-printed straps distinguished.')
except:
    (OUT/'detail_guides_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
