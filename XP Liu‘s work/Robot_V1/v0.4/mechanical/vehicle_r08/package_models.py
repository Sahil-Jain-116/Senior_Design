"""Package R08 STL geometry and validated, color-separated print plates."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json,zipfile,hashlib
import numpy as np
import trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'print_plates';OUT.mkdir(exist_ok=True)
manifest=json.loads((ROOT/'parts_manifest.json').read_text())
byname={p['name']:p for p in manifest}
checks=json.loads((ROOT/'mesh_checks.json').read_text())
assert len(checks)==len(manifest) and all(p['watertight'] and p['winding_consistent'] and p['components']==1 and p['positive_volume'] and p['fits_A2L'] for p in checks)
assert json.loads((ROOT/'interference_checks.json').read_text())==[]
assert json.loads((ROOT/'reference_checks.json').read_text())==[]
assert json.loads((ROOT/'clearance_checks.json').read_text())==[]
assert json.loads((ROOT/'service_checks.json').read_text())['failures']==[]
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';ET.register_namespace('',NS)
def sub(p,n,attrs):return ET.SubElement(p,'{'+NS+'}'+n,attrs)
types=b'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rels=b'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
reports=[]
def write_plate(name,layout,color='#B6BBC2FF'):
    model=ET.Element('{'+NS+'}model',{'unit':'millimeter','{http://www.w3.org/XML/1998/namespace}lang':'en-US'})
    sub(model,'metadata',{'name':'Title'}).text=name+' - geometry only; choose actual material and supports'
    resources=sub(model,'resources',{});build=sub(model,'build',{})
    mat=sub(resources,'basematerials',{'id':'1'});sub(mat,'base',{'name':'Selected material','displaycolor':color})
    footprints=[]
    for i,(part,x,y) in enumerate(layout,2):
        mesh=trimesh.load_mesh(ROOT/'stl'/(part+'.stl'),process=True)
        vs=np.array(mesh.vertices);vs[:,0]+=x;vs[:,1]+=y
        assert np.all(vs.min(axis=0)>=-.001) and np.all(vs.max(axis=0)<=[330,320,325]),(name,part,vs.min(axis=0),vs.max(axis=0))
        tris=vs[mesh.faces]
        # Union non-degenerate XY triangles: exact footprint, including holes/islands.
        polys=[Polygon(t[:,:2]) for t in tris if abs((t[1,0]-t[0,0])*(t[2,1]-t[0,1])-(t[1,1]-t[0,1])*(t[2,0]-t[0,0]))>.000001]
        footprint=unary_union(polys)
        for other,p in footprints:assert footprint.intersection(p).area<.01,(name,part,other)
        footprints.append((part,footprint))
        obj=sub(resources,'object',{'id':str(i),'type':'model','name':part,'pid':'1','pindex':'0'})
        m=sub(obj,'mesh',{});vertices=sub(m,'vertices',{});triangles=sub(m,'triangles',{})
        for v in mesh.vertices:sub(vertices,'vertex',{k:f'{float(n):.6f}' for k,n in zip('xyz',v)})
        for t in mesh.faces:sub(triangles,'triangle',{f'v{k+1}':str(int(n)) for k,n in enumerate(t)})
        sub(build,'item',{'objectid':str(i),'transform':f'1 0 0 0 1 0 0 0 1 {x:.6f} {y:.6f} 0'})
    path=OUT/(name+'.3mf')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',types);z.writestr('_rels/.rels',rels);z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))
    with zipfile.ZipFile(path)as z:
        reread=ET.fromstring(z.read('3D/3dmodel.model'));assert len(reread.findall(f'{{{NS}}}build/{{{NS}}}item'))==len(layout)
    reports.append(dict(file=path.name,parts=len(layout),fits_A2L=True,footprint_overlap=False,layout=[dict(part=p,x_mm=x,y_mm=y) for p,x,y in layout]))
def pack(names,prefix,color='#B6BBC2FF'):
    plates=[];current=[];x=y=8;row_h=0
    for name in sorted(names,key=lambda n:byname[n]['dimensions_mm'][1],reverse=True):
        w,h,_=byname[name]['dimensions_mm']
        if x+w>322:x=8;y+=row_h+8;row_h=0
        if y+h>312:
            plates.append(current);current=[];x=y=8;row_h=0
        assert x+w<=322 and y+h<=312
        current.append((name,x,y));x+=w+8;row_h=max(row_h,h)
    if current:plates.append(current)
    for i,layout in enumerate(plates,1):write_plate(f'{prefix}_{i:02d}',layout,color)
    return len(plates)

structure=[p['name'] for p in manifest if not p['name'].startswith(('tag_','FIT_','OPTION_'))]
used=[]
def group(names,prefix):
    assert all(n in structure for n in names)
    assert not set(names).intersection(used)
    used.extend(names)
    return pack(names,prefix)

group(['01_chassis'],'R08_CHASSIS')
group(['20_side_panel_-1'],'R08_SHELL_LEFT')
group(['20_side_panel_1'],'R08_SHELL_RIGHT')
group(['22_front_panel','23_rear_panel'],'R08_SHELL_FRONT_REAR')
group(['21_flat_roof_windshield'],'R08_ROOF')
group(['26_flat_hood','24_uwb_cap_-95','24_uwb_cap_95'],'R08_HOOD_CAPS')
group([n for n in structure if n.startswith(('05_','06_','17_','18_','16_front_'))],'R08_BRACKETS')
group([n for n in structure if n.startswith(('03_','04_','KEY_power'))],'R08_POWER')
group([n for n in structure if n.startswith(('02_','11_'))],'R08_RUNNING')
group([n for n in structure if n not in used],'R08_LOCAL_SUPPORT_FITTINGS')
assert set(used)==set(structure) and len(used)==len(set(used))
trial=[n for n in byname if n.startswith('FIT_')]
pack(trial,'R08_PIN_AND_CORNER_TRIAL')
(ROOT/'plate_checks.json').write_text(json.dumps(reports,indent=2))

import csv
params=json.loads((ROOT/'parameters.json').read_text())
with (ROOT/'pin_stock.csv').open('w',newline='',encoding='utf-8') as f:
    writer=csv.DictWriter(f,fieldnames=['name','axis','cut_length_mm','diameter_mm','retention'])
    writer.writeheader()
    for pin in params['pin_stock']:writer.writerow({k:pin[k] for k in writer.fieldnames})

# Geometry-identical tag meshes protect the already started white-carrier batch.
baseline=json.loads((ROOT/'tag_geometry_baseline.json').read_text())['sha256']
tag_checks=[]
for p in (ROOT/'stl').glob('tag_*.stl'):
    a=trimesh.load_mesh(p)
    digest=hashlib.sha256(np.round(a.vertices,6).astype('<f8').tobytes()+a.faces.astype('<i8').tobytes()).hexdigest()
    same=digest==baseline[p.name]
    assert same,p.name
    tag_checks.append({'file':p.name,'geometry_unchanged':bool(same)})
(ROOT/'tag_compatibility_checks.json').write_text(json.dumps(tag_checks,indent=2))

with zipfile.ZipFile(ROOT/'ECE445_R08_Pin_Trial.zip','w',zipfile.ZIP_DEFLATED) as z:
    for n in trial:z.write(ROOT/'stl'/(n+'.stl'),'stl/'+n+'.stl')
    for p in OUT.glob('R08_PIN_AND_CORNER_TRIAL*'):z.write(p,'print_plates/'+p.name)
    for n in ['PRINT_AND_ASSEMBLE.txt','pin_stock.csv']:z.write(ROOT/n,n)

with zipfile.ZipFile(ROOT/'ECE445_R08_Print_Optimized.zip','w',zipfile.ZIP_DEFLATED) as z:
    for folder in ['stl','print_plates']:
        for p in sorted((ROOT/folder).glob('*')):
            if p.is_file(): z.write(p,p.relative_to(ROOT).as_posix())
    for name in ['PRINT_AND_ASSEMBLE.txt','pin_stock.csv','parts_manifest.json','parameters.json','tag_layout.json','plate_checks.json','mesh_checks.json','tag_decode_checks.json','tag_compatibility_checks.json','fusion_reopen_check.json','ECE445_R08_Fusion.f3d','ECE445_R08.step','fusion_exterior.png','fusion_interior.png','fusion_supports.png']:
        z.write(ROOT/name,name)
print(json.dumps({'structure_parts':len(structure),'trial_parts':len(trial),'plates':len(reports),'pins_per_robot':len(params['pin_stock']),'pin_stock_total_mm':sum(p['cut_length_mm'] for p in params['pin_stock']),'tag_parts_unchanged':len(tag_checks)}))
