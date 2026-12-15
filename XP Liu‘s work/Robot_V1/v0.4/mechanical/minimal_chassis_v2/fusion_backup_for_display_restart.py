"""Back up this task's open documents before a controlled Fusion-only restart."""
import adsk.core as c,adsk.fusion as f,json,datetime
from pathlib import Path
OUT=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v2')
app=c.Application.get();docs=[app.documents.item(i) for i in range(app.documents.count)]
folder=OUT/('display_recovery_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));folder.mkdir()
report=[]
for i,doc in enumerate(docs):
    d=f.Design.cast(doc.products.itemByProductType('DesignProductType'))
    assert d, 'Unexpected non-design document; stop before closing'
    names=[o.component.name for o in d.rootComponent.occurrences]
    assert ('ECE445 M02' in doc.name or doc.name=='Untitled') and names and all(n.startswith(('01_BASE','02_MOTOR','03_CASTER','04_PHONE','05_UWB','06_TAG','REF_','FIT_')) for n in names), 'Unknown document; do not close'
    path=folder/(str(i+1).zfill(2)+'_'+('coupons' if 'coupons' in doc.name else 'chassis')+'.f3d')
    assert d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(path)))
    assert path.exists() and path.stat().st_size>1000
    report.append({'index':i,'name':doc.name,'backup':str(path),'bytes':path.stat().st_size})
(OUT/'display_recovery_backups.json').write_text(json.dumps(report,indent=2))
print('All '+str(len(report))+' task documents backed up. Closing only these documents.')
for doc in reversed(docs):assert doc.close(False)
