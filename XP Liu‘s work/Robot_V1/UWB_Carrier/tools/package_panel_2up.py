"""Package checked native CAD and the two-up fabrication upload separately."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[1];D=R/'panel_2up'
report=json.loads((D/'Verification.json').read_text());exports=json.loads((D/'Export_Verification.json').read_text())
assert report['status']=='PASS' and exports['status'].startswith('PASS')
assert hashlib.sha256((D/'UWB_Carrier_2up.kicad_pcb').read_bytes()).hexdigest()==report['panel_sha256']
for name,meta in exports['files'].items():assert hashlib.sha256((D/'fabrication'/name).read_bytes()).hexdigest()==meta['sha256']
fabzip=R.parent/'UWB_Carrier_2up_Fabrication.zip';cadzip=R.parent/'UWB_Carrier_2up_KiCad_Project.zip'
fabfiles=sorted(p for p in (D/'fabrication').iterdir() if p.is_file())
assert {'.gtl','.gbl','.gts','.gbs','.gto','.gbo','.gm1','.drl'}<={p.suffix for p in fabfiles}
with zipfile.ZipFile(fabzip,'w',zipfile.ZIP_DEFLATED) as z:
    for f in fabfiles:z.write(f,f.name)
roots=['UWB_Carrier.kicad_pro','UWB_Carrier.kicad_sch','UWB_Carrier.kicad_pcb','UWB_Carrier.kicad_sym','fp-lib-table','sym-lib-table','README.txt','Free_Parts_Review.txt','Connections.csv','Draft_References.csv']
cadfiles=[R/n for n in roots]
for folder in ['UWB_Carrier.pretty','sources','review','panel_2up']:
    cadfiles += [f for f in (R/folder).rglob('*') if f.is_file() and not f.name.startswith('Panel_3up') and f.suffix not in ['.zip','.lck']]
# Include the manufacturer's original module manual without altering the original.
manual=R.parent/'procurement/sources/MaUWB_manual.pdf'
with zipfile.ZipFile(cadzip,'w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(cadfiles):z.write(f,'UWB_Carrier/'+f.relative_to(R).as_posix())
    z.write(manual,'UWB_Carrier/sources/MaUWB_manual.pdf')
for zp in [fabzip,cadzip]:
    with zipfile.ZipFile(zp) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(set(z.namelist()))
        if zp==fabzip:
            for f in fabfiles:assert hashlib.sha256(z.read(f.name)).digest()==hashlib.sha256(f.read_bytes()).digest()
        else:
            assert 'UWB_Carrier/panel_2up/UWB_Carrier_2up.kicad_pcb' in z.namelist()
            assert 'UWB_Carrier/UWB_Carrier.pretty/MAUWBM_Manual_Numbering.kicad_mod' in z.namelist()
result={'status':'PASS','archives':[{ 'path':str(z),'bytes':z.stat().st_size,'sha256':hashlib.sha256(z.read_bytes()).hexdigest()} for z in [fabzip,cadzip]],'panel_size_mm':[66,40],'quantity_instruction':'5 full panels = 10 bare carriers; populate 6.','submitted':False}
(D/'Package_Manifest.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
