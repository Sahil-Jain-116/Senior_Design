"""Package checked prototype meshes and a geometry-only first-fit 3MF plate."""
import hashlib
import json
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import trimesh

ROOT=Path(__file__).resolve().parent
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('',NS)
def elem(tag,*a,**k):return ET.Element('{'+NS+'}'+tag,*a,**k)
def sub(parent,tag,attrib):return ET.SubElement(parent,'{'+NS+'}'+tag,attrib)
layout=[('05_phone_mast',10,10),('06_phone_cradle',85,10),('07_phone_jaw_left',200,10),
        ('08_phone_jaw_right',225,10),('09_motor_saddle_left',270,10),
        ('11_caster_spacer',200,75),('12_uwb_mount_left',200,120)]
checks=json.loads((ROOT/'mesh_checks.json').read_text())
assert len(checks)==20 and all(c['watertight'] and c['winding_consistent'] and c['positive_volume'] and c['components']==1 and c['fits_A2L'] for c in checks)
model=elem('model',{'unit':'millimeter','{http://www.w3.org/XML/1998/namespace}lang':'en-US'})
meta=sub(model,'metadata',{'name':'Title'});meta.text='ECE445 R01 first fit parts - geometry only'
resources=sub(model,'resources',{});build=sub(model,'build',{})
boxes=[]
for i,(name,x,y) in enumerate(layout,1):
    mesh=trimesh.load_mesh(ROOT/'stl'/(name+'.stl'),process=True)
    assert mesh.is_watertight and mesh.is_winding_consistent
    obj=sub(resources,'object',{'id':str(i),'type':'model','name':name})
    m=sub(obj,'mesh',{});vs=sub(m,'vertices',{});ts=sub(m,'triangles',{})
    for v in mesh.vertices:sub(vs,'vertex',{c:format(float(n),'.7f') for c,n in zip('xyz',v)})
    for t in mesh.faces:sub(ts,'triangle',{f'v{k+1}':str(int(n)) for k,n in enumerate(t)})
    sub(build,'item',{'objectid':str(i),'transform':f'1 0 0 0 1 0 0 0 1 {x} {y} 0'})
    w,l,h=mesh.extents;assert x+w<330 and y+l<320 and h<325
    boxes.append((x,y,x+w,y+l))
for i,a in enumerate(boxes):
    for b in boxes[i+1:]:assert min(a[2],b[2])<=max(a[0],b[0]) or min(a[3],b[3])<=max(a[1],b[1])
types=b'''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'''
rels=b'''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'''
plate=ROOT/'ECE445_R01_First_Fit.3mf'
with zipfile.ZipFile(plate,'w',zipfile.ZIP_DEFLATED)as z:
    z.writestr('[Content_Types].xml',types);z.writestr('_rels/.rels',rels)
    z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))
with zipfile.ZipFile(plate)as z:
    parsed=ET.fromstring(z.read('3D/3dmodel.model'))
    assert len(parsed.findall(f'{{{NS}}}resources/{{{NS}}}object'))==7
    assert len(parsed.findall(f'{{{NS}}}build/{{{NS}}}item'))==7
first=ROOT/'ECE445_R01_First_Fit.zip'
with zipfile.ZipFile(first,'w',zipfile.ZIP_DEFLATED)as z:
    for name,_,_ in layout:z.write(ROOT/'stl'/(name+'.stl'),'stl/'+name+'.stl')
    z.write(plate,plate.name);z.write(ROOT/'PRINT_AND_ASSEMBLE.txt','PRINT_AND_ASSEMBLE.txt')
full=ROOT/'ECE445_R01_Complete_Model.zip'
with zipfile.ZipFile(full,'w',zipfile.ZIP_DEFLATED)as z:
    for p in sorted((ROOT/'stl').glob('*.stl')):z.write(p,'stl/'+p.name)
    for name in ['robot_shell.js','manifold_adapter.js','run_export.mjs','export_model.js','check_interference.js','check_model.py','package_models.py','package.json','parameters.json','parts_manifest.json','mesh_checks.json','interference_checks.json','PRINT_AND_ASSEMBLE.txt','interactive_preview.png','camera_center_preview.png','interior_preview.png','ECE445_R01_First_Fit.3mf']:
        z.write(ROOT/name,name)
for p in [plate,first,full]:
    print(p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
