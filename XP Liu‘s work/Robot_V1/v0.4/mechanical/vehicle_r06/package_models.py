"""Package R06 STL geometry and validated, color-separated print plates."""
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
dark=[p for p in structure if p.startswith(('22_','23_','24_','25_'))]
first=['FIT_slide_guide','FIT_slide_card','FIT_white_pocket','09_motor_saddle_left','11_caster_spacer','05_landscape_bridge','06_landscape_cradle','07_landscape_jaw_negative_x','08_landscape_jaw_positive_x','16_esp32cam_seat','16_esp32cam_front_seat','03_power_cassette','OPTION_camera_blank']
first=[p['name'] for p in manifest if p['name'].startswith('FIT_') and p['name']!='FIT_black_inlay']+['19_shell_latch_1','KEY_shell_latch_1','03_power_cassette','KEY_power_-88','KEY_power_74','17_uwb_chassis_tower_1','KEY_uwb_1','16_front_sensor_bridge','16_rear_esp_bridge','05_phone_strap_bridge','09_motor_saddle_1','11_caster_tie_spacer']
n=pack([p for p in structure if p not in dark],'STRUCTURE')+pack(dark,'DARK_TRIM','#101010FF');first_count=pack(first,'FIRST_FIT')
write_plate('FIRST_FIT_BLACK',[('FIT_black_inlay',10,10)],'#080808FF')
layout=json.loads((ROOT/'tag_layout.json').read_text())['tags']
def add_tag(white,black,tid,x,y):
    half=layout[tid]['carrier_m']*500
    white.append((f'tag_{tid:02d}_white',x,y))
    for p in manifest:
        if p['name'].startswith(f'tag_{tid:02d}_black_'):
            ox,oy,_=p['print_origin_mm'];black.append((p['name'],x+half+ox,y+half+oy))
white=[];black=[]
add_tag(white,black,0,10,10);add_tag(white,black,3,90,10)
write_plate('FIRST_TAG_WHITE',white,'#FFFFFFFF');write_plate('FIRST_TAG_BLACK',black,'#080808FF')
for robot in range(3):
    white=[];black=[]
    for face,(x,y) in enumerate([(242,10),(242,90),(10,10),(126,10),(10,126),(126,126)]):
        add_tag(white,black,robot*6+face,x,y)
    write_plate(f'{chr(65+robot)}_WHITE',white,'#FFFFFFFF');write_plate(f'{chr(65+robot)}_BLACK',black,'#080808FF')
latch_trial=['FIT_latch_chassis_section','FIT_latch_shell_section','19_shell_latch_1','KEY_shell_latch_1','FIT_T_socket_20','FIT_T_socket_30','FIT_T_socket_40','FIT_T_tenon','FIT_PLA_flexure']
pack(latch_trial,'LATCH_TRIAL')
(ROOT/'plate_checks.json').write_text(json.dumps(reports,indent=2))
with zipfile.ZipFile(ROOT/'ECE445_R06_PLA_Latch_Test.zip','w',zipfile.ZIP_DEFLATED)as z:
    for name in latch_trial:z.write(ROOT/'stl'/(name+'.stl'),'stl/'+name+'.stl')
    for p in OUT.glob('LATCH_TRIAL*'):z.write(p,'print_plates/'+p.name)
    z.write(ROOT/'PRINT_AND_ASSEMBLE.txt','PRINT_AND_ASSEMBLE.txt')
with zipfile.ZipFile(ROOT/'ECE445_R06_First_Fit.zip','w',zipfile.ZIP_DEFLATED)as z:
    tag_parts=[p['name'] for p in manifest if p.get('tag_id') in [0,3]]
    for name in first+['FIT_black_inlay']+tag_parts:z.write(ROOT/'stl'/(name+'.stl'),'stl/'+name+'.stl')
    for p in OUT.glob('FIRST_*'):z.write(p,'print_plates/'+p.name)
    z.write(ROOT/'PRINT_AND_ASSEMBLE.txt','PRINT_AND_ASSEMBLE.txt')
with zipfile.ZipFile(ROOT/'ECE445_R06_Complete_Model.zip','w',zipfile.ZIP_DEFLATED)as z:
    for p in sorted(ROOT.rglob('*')):
        if p.is_file() and p.suffix!='.zip' and '__pycache__' not in p.parts:z.write(p,p.relative_to(ROOT).as_posix())
print(json.dumps(dict(structure_parts=len(structure),structure_plates=n,first_fit_plates=first_count+3,total_plates=len(reports),all_plates_valid=True)))
for p in ROOT.glob('*.zip'):print(p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
