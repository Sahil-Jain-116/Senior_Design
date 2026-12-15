"""One optional flat-print adapter for the narrower purchased Pololu3692."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v4')
try:
    exec((OUT/'fusion_build_complete.py').read_text().split('\ndef run():')[0])
    APP=c.Application.get();doc=APP.documents.add(c.DocumentTypes.FusionDesignDocumentType);doc.name='M04 OPTIONAL - one Pololu3692 sensor adapter'
    D=f.Design.cast(APP.activeProduct);D.designType=f.DesignTypes.ParametricDesignType;ROOT=D.rootComponent;PARTS=[]
    co=comp('OPTIONAL_Pololu3692_to_common_ToF_slot');x=32.8
    # Common mounting outside width25.4; front tongues fit the2.8-deep guide.
    rect(co,'Bottom common-slot tongue',x-12.7,-140,25.4,2,20,2)
    rect(co,'Bottom shelf clear of rear retaining lips',x-12,-138,24,3.4,20,2)
    for xx in [x-12,x+7]:rect(co,'Open frame side',xx,-138,5,3.4,22,18)
    for xx in [x-12.7,x+10]:rect(co,'Common groove tongue',xx,-140,2.7,2,22,18)
    rect(co,'Top frame connection',x-12,-137.6,24,3,38,2)
    # Mounting holes from official irs11a DXF: x0.4in,y0.1/0.6in.
    # The0.5 x0.7in board is centered; installed bottom is22.
    rect(co,'Mounting-hole support strip',x+1.3,-137.6,5.7,3,22,18)
    for z in [24.54,37.24]:
        hole_y(co,'Pololu2.2 hole clearance',x+3.81,-136.1,z,2.4,8)
        hole_y(co,'Narrow tie return',x+9.5,-137,z,2.4,8)
    for xx in [x-10.16,x+10.16]:hole_y(co,'Adapter-to-chassis tether',xx,-137,26,2.4,8)
    assert co.bRepBodies.count==1
    for b in co.bRepBodies:b.name=co.name
    out=OUT/'optional_pololu';out.mkdir(exist_ok=True)
    op=D.exportManager.createSTLExportOptions(co,str(out/'Pololu3692_adapter_assembly_coords.stl'));op.meshRefinement=f.MeshRefinementSettings.MeshRefinementHigh;D.exportManager.execute(op)
    ref=comp('REF_Pololu3692_outline_only')
    rect(ref,'Vendor PCB outline',x-6.35,-138.8,12.7,1.2,22,17.78)
    for z in [24.54,37.24]:hole_y(ref,'Vendor mounting hole',x+3.81,-139.4,z,2.2,4)
    for b in ref.bRepBodies:b.name=ref.name
    issues=[]
    for i in range(D.timeline.count):
        en=D.timeline.item(i).entity
        if en and hasattr(en,'healthState') and en.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:issues.append(en.errorOrWarningMessage)
    assert not issues
    ents=c.ObjectCollection.create();ents.add(ROOT.occurrences.item(0));ents.add(ROOT.occurrences.item(1));inp=D.createInterferenceInput(ents);inp.areCoincidentFacesIncluded=False;inter=D.analyzeInterference(inp)
    volumes=[inter.item(i).interferenceBody.volume*1000 for i in range(inter.count)] if inter else []
    assert not any(v>.005 for v in volumes),volumes
    D.exportManager.execute(D.exportManager.createFusionArchiveExportOptions(str(out/'M04_Pololu3692_adapter.f3d')))
    (out/'audit.json').write_text(json.dumps({'source':'https://www.pololu.com/file/0J1193/irs11a-drill.dxf','source_units':'inch, matched0.5 x0.7in drawing','hole_centers_from_lower_left_mm':[[10.16,2.54],[10.16,15.24]],'hole_diameter_mm':2.2,'feature_errors':issues,'outline_interference_volumes_mm3':volumes,'notes':'Only the narrower Pololu location needs this adapter. Two1.5 mm ties through vendor holes and adjacent returns; header side stays open. Received populated fit untested.'},indent=2))
    APP.activeViewport.fit();APP.activeViewport.refresh();adsk.doEvents();print('Optional Pololu adapter saved; one closed native part.')
except:
    (OUT/'pololu_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
