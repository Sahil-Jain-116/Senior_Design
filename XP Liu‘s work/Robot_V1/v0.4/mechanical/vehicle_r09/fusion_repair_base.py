"""Replace an incomplete multi-body feature result with the exact native source solid."""
import adsk.core as c, adsk.fusion as f, importlib.util, json, traceback
from pathlib import Path
OUT=Path(__file__).parent
def run(context):
    try:
        app=c.Application.get();design=f.Design.cast(app.activeProduct)
        spec=importlib.util.spec_from_file_location('r09_native_source',OUT/'fusion_build.py')
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        data=mod.DATA;part=next(p for p in data['parts'] if p['name']=='01_chassis')
        native=mod.temp(part['node']);expected=data['nodes'][part['node']]['volume']
        diffs=[]
        for i,b in mod.CACHE.items():
            if b and abs(b.volume*1000-data['nodes'][i]['volume'])>2:
                diffs.append({'node':i,'op':data['nodes'][i]['op'],'native':b.volume*1000,'source':data['nodes'][i]['volume']})
        (OUT/'fusion_volume_debug.json').write_text(json.dumps(sorted(diffs,key=lambda d:d['node']),indent=2))
        assert native.isSolid and abs(native.volume*1000/expected-1)<.005,(native.volume*1000,expected)
        comp=next(q for q in design.allComponents if q.name=='01_chassis')
        for old in list(comp.bRepBodies):comp.features.removeFeatures.add(old)
        body=mod.add_base(comp,native,'Exact source solid - integrated chassis')
        body.name='01_chassis';design.computeAll()
        em=design.exportManager;em.execute(em.createFusionArchiveExportOptions(str(OUT/'ECE445_R09_Fusion.f3d')))
        (OUT/'fusion_base_repair_check.json').write_text(json.dumps({'native_volume_mm3':native.volume*1000,'source_volume_mm3':expected,'bodies':comp.bRepBodies.count,'solid':body.isSolid},indent=2))
    except:
        (OUT/'fusion_repair_error.txt').write_text(traceback.format_exc())
