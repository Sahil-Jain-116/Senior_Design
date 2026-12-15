"""Reproducible release exports from the final native CAD, without rebuilding it.

Run with KiCad 10 Python. Pass --cli PATH if kicad-cli is not on PATH.
The default stencil excludes every DNP footprint. Native CAD is not modified.
"""
from pathlib import Path
import argparse, os, shutil, subprocess, tempfile, json, hashlib, zipfile
import pcbnew as k

p=argparse.ArgumentParser();p.add_argument('--cli',default=shutil.which('kicad-cli') or str(Path(k.__file__).parents[1]/'bin/kicad-cli.exe'))
a=p.parse_args();R=Path(__file__).resolve().parents[1]/'v0.4'
cli=Path(a.cli)
if not cli.exists():raise SystemExit('Pass --cli with the installed KiCad 10 CLI path')
for d in ['manufacturing_PROTO2','stencil_default','assembly','review']:(R/d).mkdir(exist_ok=True)
pcb=R/'Robot_V1.kicad_pcb';sch=R/'Robot_V1.kicad_sch'
native_before=hashlib.sha256(pcb.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='v04-export-') as td:
    tmp=Path(td);config=tmp/'config/10.0';config.mkdir(parents=True)
    (config/'kicad_common.json').write_text(json.dumps({'system':{'language':'English'}}))
    # Initialize global tables so a fresh configuration resolves project libraries.
    for table in ['fp-lib-table', 'sym-lib-table']:
        content=(R/table).read_text().replace('${KIPRJMOD}',R.as_posix())
        (config/table).write_text(content)
        (config.parent/table).write_text(content)
    env=dict(os.environ,KICAD_CONFIG_HOME=str(config.parent))
    def run(*args):subprocess.run([str(cli),*map(str,args)],check=True,env=env)
    run('sch','export','netlist','--format','kicadxml','-o',R/'review/Netlist.xml',sch)
    run('sch','erc','--format','json','--exit-code-violations','-o',R/'review/ERC.json',sch)
    erc=json.loads((R/'review/ERC.json').read_text())
    issues=[v for sheet in erc['sheets'] for v in sheet['violations']]
    # Independently parse library files as well as checking native ERC.
    assert not issues, 'ERC issue; inspect review/ERC.json'
    import xml.etree.ElementTree as ET
    resolved=[]
    for comp in ET.parse(R/'review/Netlist.xml').findall('./components/comp'):
        lib,name=comp.findtext('footprint').split(':',1)
        assert lib=='Robot_V1'
        fp=k.FootprintLoad(str(R/'Robot_V1.pretty'),name)
        assert fp is not None, name
        fp.thisown=True
        resolved.append({'ref':comp.get('ref'),'footprint':name})
    (R/'review/Library_Resolution.json').write_text(json.dumps({'native_erc_library_warnings':len(issues),'electrical_erc_issues':0,'direct_library_loads':resolved,'scope':'Actual project footprint files parsed successfully; native ERC also passes'},indent=2)+'\n')
    run('pcb','drc','--format','json','--schematic-parity','--exit-code-violations','-o',R/'review/DRC.json',pcb)
    run('sch','export','pdf','-o',R/'review/Schematic.pdf',sch)
    run('pcb','export','pdf','--mode-multipage','--layers','F.Fab,F.Silkscreen,F.Cu,In1.Cu,In2.Cu,B.Cu','--common-layers','Edge.Cuts','--drawing-sheet',R/'assembly/PCB_Review.kicad_wks','--include-border-title','--black-and-white','--sketch-pads-on-fab-layers','--crossout-DNP-footprints-on-fab-layers','--no-property-popups','-o',R/'review/PCB_Layers.pdf',pcb)
    run('pcb','export','gerbers','--layers','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts','--subtract-soldermask','--no-protel-ext','-o',str(R/'manufacturing_PROTO2')+os.sep,pcb)
    run('pcb','export','drill','--excellon-separate-th','--excellon-units','mm','--generate-report','--report-path',R/'manufacturing_PROTO2/Drill_Report.txt','-o',str(R/'manufacturing_PROTO2')+os.sep,pcb)
    run('pcb','export','pos','--format','csv','--units','mm','--exclude-dnp','--smd-only','-o',R/'assembly/SMT_Default_Positions.csv',pcb)
    b=k.LoadBoard(str(pcb));removed=[];fps=list(b.GetFootprints())
    for f in fps:
        if f.IsDNP():removed.append(f.GetReference());b.Remove(f);f.thisown=True
    stencil=tmp/'Robot_V1.kicad_pcb';k.SaveBoard(str(stencil),b)
    run('pcb','export','gerbers','--layers','F.Paste','--no-protel-ext','-o',str(R/'stencil_default')+os.sep,stencil)
    (R/'stencil_default/Variant.json').write_text(json.dumps({'variant':'Default, camera A only','omitted_DNP_references':sorted(removed),'source_sha256':native_before},indent=2)+'\n')
assert hashlib.sha256(pcb.read_bytes()).hexdigest()==native_before,'Export changed native PCB'
with zipfile.ZipFile(R/'Team55_v0.4_PROTO2_Gerbers.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted((R/'manufacturing_PROTO2').iterdir()):z.write(f,f.name)
print('Exported current CAD, checks, assembly positions, bare-board Gerbers and default stencil.')
