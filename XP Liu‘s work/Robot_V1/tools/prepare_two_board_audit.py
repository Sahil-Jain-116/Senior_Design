"""Make isolated CAD snapshots for an independent dated electrical audit."""
from pathlib import Path
import shutil, json, hashlib
R=Path(__file__).resolve().parents[1]
O=R/'verification_2026-10-29'
O.mkdir(exist_ok=True)
manifest={}
for name,source,stem in [('main',R/'v0.4','Robot_V1'),('carrier',R/'UWB_Carrier','UWB_Carrier')]:
    target=O/name
    target.mkdir(exist_ok=True)
    (target/'review').mkdir(exist_ok=True)
    for f in source.iterdir():
        if f.is_file() and (f.suffix in ['.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_sym','.kicad_dru','.csv'] or f.name in ['fp-lib-table','sym-lib-table']):
            shutil.copy2(f,target/f.name)
            manifest[str(f.relative_to(R))]=hashlib.sha256(f.read_bytes()).hexdigest()
        elif f.is_dir() and f.name.endswith('.pretty'):
            shutil.copytree(f,target/f.name,dirs_exist_ok=True)
            for q in f.rglob('*'):
                if q.is_file():manifest[str(q.relative_to(R))]=hashlib.sha256(q.read_bytes()).hexdigest()
    # Restore ignored categories on a separate project copy, never on source CAD.
    strict=O/(name+'_strict')
    shutil.copytree(target,strict,dirs_exist_ok=True)
    pro=strict/(stem+'.kicad_pro')
    cfg=json.loads(pro.read_text())
    changes=[]
    def walk(o,path=''):
        if isinstance(o,dict):
            for k,v in list(o.items()):
                if k=='rule_severities':
                    for key,severity in v.items():
                        if severity=='ignore':v[key]='warning';changes.append(path+'/'+key)
                elif k in ['drc_exclusions','erc_exclusions'] and isinstance(v,list):
                    if v:changes.append(path+'/'+k)
                    o[k]=[]
                else:walk(v,path+'/'+k)
        elif isinstance(o,list):
            for v in o:walk(v,path)
    walk(cfg)
    pro.write_text(json.dumps(cfg,indent=2))
    (strict/'Restored_Checks.json').write_text(json.dumps(changes,indent=2))
panel=R/'UWB_Carrier/panel_2up/UWB_Carrier_2up.kicad_pcb'
manifest[str(panel.relative_to(R))]=hashlib.sha256(panel.read_bytes()).hexdigest()
(O/'Input_Hashes.json').write_text(json.dumps(manifest,indent=2))
print('Isolated main/carrier and stricter-rule snapshots prepared; source CAD unchanged.')
