"""Separate native coupon document: no print submission."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v2')
try:
    helpers=(OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0]
    helpers=helpers.replace('def make_rail(co,label,size,origin,angle,zparam):','def make_rail(co,label,size,origin,angle,zparam):').replace('top=42 if size==50 else 58','top=bottom+30')
    exec(helpers)
    APP=c.Application.get();doc=APP.documents.add(c.DocumentTypes.FusionDesignDocumentType);doc.name='ECE445 M02 - interface fit coupons'
    D=f.Design.cast(APP.activeProduct);D.designType=f.DesignTypes.ParametricDesignType;ROOT=D.rootComponent;PARTS=[]
    for k,d in enumerate([1.9,2,2.1,2.2]):
        co=comp('FIT_PIN_'+str(d).replace('.','p'))
        rect(co,'Same horizontal bore orientation',k*25,0,16,12,0,8)
        hole_y(co,'Filament nominal '+str(d),k*25+8,6,4,d,16)
    co=comp('FIT_TENON_12x16')
    rect(co,'Test tongue',0,30,12,16,0,6);hole_y(co,'Cross pin',6,38,3,2.1,20)
    for k,gap in enumerate([.2,.3,.4]):
        x=k*35;co=comp('FIT_SOCKET_side_clearance_'+str(gap).replace('.','p'))
        rect(co,'Bearing floor',x,65,28,28,0,3)
        rect(co,'Open-ended cheeks',x+3,68,22,22,3,9)
        rect(co,'Trial mortise',x+3,79-8-gap,15+gap,16+2*gap,3,9,'cut')
        hole_y(co,'Cross pin through both receiver cheeks',x+12,79,6,2.1,26)
    for k,size in enumerate([50,80]):
        half=(1.25*size+6)/2;par='coupon_center_'+str(size);D.userParameters.add(par,val(half+1.5),'mm','Original bottom stop at Z0')
        co=comp('FIT_TAG_'+str(size)+'_full_width_rail_30mm');make_rail(co,'Locked slide section',size,[k*140,130],0,par)
    folder=OUT/'coupons_stl';folder.mkdir(exist_ok=True);report=[]
    for o in PARTS:
        opts=D.exportManager.createSTLExportOptions(o.component,str(folder/(o.component.name+'.stl')));opts.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(opts)
        report.append({'name':o.component.name,'solids':o.component.bRepBodies.count})
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(OUT/'ECE445_M02_fit_coupons.f3d')))
    (OUT/'coupon_report.json').write_text(json.dumps(report,indent=2));print('Fit coupons saved; none sent to printer.')
except:
    (OUT/'coupons_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
