import adsk.core as c, adsk.fusion as f, adsk, json, traceback
from pathlib import Path
OUT=Path(__file__).parent
def run(context):
    try:
        app=c.Application.get();design=f.Design.cast(app.activeProduct);root=design.rootComponent
        assert any(comp.name=='06_phone_band_cradle' for comp in design.allComponents)
        report=[];appearances=[]
        for ap in design.appearances:
            props=[]
            for prop in ap.appearanceProperties:
                cp=c.ColorProperty.cast(prop)
                if cp:
                    v=cp.value;props.append({'id':prop.id,'name':prop.name,'rgba':[v.red,v.green,v.blue,v.opacity]})
            appearances.append({'name':ap.name,'colors':props})
        (OUT/'fusion_appearance_debug.json').write_text(json.dumps(appearances,indent=2))
        for occ in root.occurrences:
            comp=occ.component
            if comp.bRepBodies.count>1:
                bodies=list(comp.bRepBodies);tools=c.ObjectCollection.create()
                for b in bodies[1:]:tools.add(b)
                ci=comp.features.combineFeatures.createInput(bodies[0],tools);ci.operation=f.FeatureOperations.JoinFeatureOperation
                co=comp.features.combineFeatures.add(ci);co.name='Join retained rail lips to keyed panel'
            report.append({'name':comp.name,'bodies':comp.bRepBodies.count,'solid':all(b.isSolid for b in comp.bRepBodies),'volume_mm3':sum(b.volume for b in comp.bRepBodies)*1000,'appearance':[b.appearance.name if b.appearance else None for b in comp.bRepBodies]})
        design.computeAll();em=design.exportManager;em.execute(em.createFusionArchiveExportOptions(str(OUT/'ECE445_R08_Fusion.f3d')));em.execute(em.createSTEPExportOptions(str(OUT/'ECE445_R08.step')))
        (OUT/'fusion_final_check.json').write_text(json.dumps(report,indent=2))
    except:(OUT/'fusion_finish_error.txt').write_text(traceback.format_exc())
