"""Audit Fusion exports and create offline A2L projects, without printer access."""
from pathlib import Path
import json,zipfile,copy,hashlib,math
import numpy as np,trimesh
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from xml.etree import ElementTree as ET
OUT=Path(__file__).parent;OLD=OUT.parent/'vehicle_r10'
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('',NS)
def T(name):return '{'+NS+'}'+name
def sect(mesh,axis,coord,convert):
    normal=np.eye(3)[axis];origin=np.zeros(3);origin[axis]=coord
    path=mesh.section(plane_origin=origin,plane_normal=normal)
    assert path is not None
    geom=Polygon()
    for ring in path.discrete:
        poly=Polygon([convert(v) for v in ring])
        if poly.area>1e-8:geom=geom.symmetric_difference(poly)
    return geom.buffer(0)
def expected(size):
    half=(size*1.25+6)/2;ins=half+.25;out=ins+6.25;ledge=half-2
    return unary_union([box(ins,-3.4,out,2.4),box(ledge,-5.6,out,-3.4),box(ledge,0,out,2.4)]).difference(Polygon([(ledge,-3.39),(ins,-3.39),(ledge,-5.65)]))
def validate_rails():
    frame=trimesh.load_mesh(OUT/'stl_review_only/06_TAG_FRAME_one_piece_lift_off.stl')
    old=trimesh.load_mesh(OUT.parent/'vehicle_r07/stl/FIT_chamfered_tag_rail.stl')
    coupon=sect(old,0,25,lambda v:(51+v[1],2.4-v[2])).intersection(box(51,-5.6,59.5,2.4))
    checks=[]
    for size,origin,angle in [(50,(89,-151),0),(80,(133,108),90),(80,(-60,166),180),(80,(-133,108),270)]:
        a=math.radians(angle);ca=round(math.cos(a),8);sa=round(math.sin(a),8)
        def conv(v):
            x=v[0]-127-origin[0];y=v[1]-145-origin[1]
            return (ca*x+sa*y,sa*x-ca*y)
        half=(size*1.25+6)/2;ex=expected(size)
        actual=sect(frame,2,35,conv).intersection(box(half-2,-5.6,half+6.5,2.4))
        error=actual.symmetric_difference(ex).area
        checks.append({'size':size,'angle':angle,'actual_section_mm2':actual.area,'formula_symmetric_difference_mm2':error,'pass':error<.003})
    checks.append({'name':'Original R07 coupon versus locked formula','symmetric_difference_mm2':coupon.symmetric_difference(expected(80)).area,'pass':coupon.symmetric_difference(expected(80)).area<.003})
    (OUT/'rail_section_verification.json').write_text(json.dumps(checks,indent=2))
    return checks
def audit_tags():
    baseline=json.loads((OUT.parent/'minimal_chassis_v1/tag_preservation_audit.json').read_text())
    # Recheck file hashes against the previous successful audit, then retain both.
    files=[];previous={x['file']:x['file_sha256'] for x in baseline['files']}
    for p in sorted((OLD/'stl').glob('tag_*.stl')):
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        files.append({'name':p.name,'sha256':digest,'matches_previous_baseline':digest==previous.get(p.name)})
    assert all(x['matches_previous_baseline']for x in files)and len(files)==46
    (OUT/'tag_file_hashes.json').write_text(json.dumps({'untouched_source':'../vehicle_r10/stl/tag_*.stl','files':files,'count':len(files),'previous_audit':'../minimal_chassis_v1/tag_preservation_audit.json'},indent=2))
    return files
def orient(mesh,name):
    m=mesh.copy()
    if name.startswith('03_'):m.apply_transform(trimesh.transformations.rotation_matrix(math.pi,[1,0,0]))
    elif name.startswith('04_'):
        # Outer vertical shoe face down: the retaining stop has broad bed contact.
        angle=math.pi/2 if 'right' in name else -math.pi/2
        m.apply_transform(trimesh.transformations.rotation_matrix(angle,[0,1,0]))
    elif name.startswith('05_'):m.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[1,0,0]))
    elif name.startswith('06_'):m.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[0,0,1]))
    m.apply_translation(-m.bounds[0]);return m
def pack3mf(name,entries,settings):
    model=ET.Element(T('model'),{'unit':'millimeter','{http://www.w3.org/XML/1998/namespace}lang':'en-US'})
    ET.SubElement(model,T('metadata'),{'name':'Application'}).text='ECE445 clean Fusion M02'
    ET.SubElement(model,T('metadata'),{'name':'Title'}).text=name+' - FIT REVIEW, NOT PRINT AUTHORIZATION'
    resources=ET.SubElement(model,T('resources'));build=ET.SubElement(model,T('build'))
    cfg=ET.Element('config');plate=ET.SubElement(cfg,'plate')
    for k,v in [('plater_id','1'),('plater_name',name),('locked','false')]:ET.SubElement(plate,'metadata',{'key':k,'value':v})
    bounds=[]
    for i,(part,m,x,y) in enumerate(entries,1):
        obj=ET.SubElement(resources,T('object'),{'id':str(i),'type':'model','name':part});me=ET.SubElement(obj,T('mesh'));ve=ET.SubElement(me,T('vertices'));fa=ET.SubElement(me,T('triangles'))
        for v in m.vertices:ET.SubElement(ve,T('vertex'),dict(zip(('x','y','z'),(f'{t:.6f}'for t in v))))
        for face in m.faces:ET.SubElement(fa,T('triangle'),dict(zip(('v1','v2','v3'),map(str,face))))
        ET.SubElement(build,T('item'),{'objectid':str(i),'transform':f'1 0 0 0 1 0 0 0 1 {x:.6f} {y:.6f} 0','printable':'1'})
        ob=ET.SubElement(cfg,'object',{'id':str(i)});ET.SubElement(ob,'metadata',{'key':'name','value':part});ET.SubElement(ob,'metadata',{'key':'extruder','value':'1'})
        ins=ET.SubElement(plate,'model_instance')
        for k,v in [('object_id',str(i)),('instance_id','0'),('identify_id',str(i))]:ET.SubElement(ins,'metadata',{'key':k,'value':v})
        bounds.append({'part':part,'min':[x,y,0],'max':[x+m.extents[0],y+m.extents[1],m.extents[2]]})
    types='<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
    rels='<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
    folder=OUT/'print_projects';folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(folder/(name+'.3mf'),'w',zipfile.ZIP_DEFLATED)as z:
        z.writestr('[Content_Types].xml',types);z.writestr('_rels/.rels',rels);z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True));z.writestr('Metadata/model_settings.config',ET.tostring(cfg,encoding='utf-8',xml_declaration=True));z.writestr('Metadata/project_settings.config',json.dumps(settings,indent=2))
    return bounds
def main():
    meshes={};audit=[];(OUT/'stl_print_oriented').mkdir(exist_ok=True)
    for p in sorted((OUT/'stl_review_only').glob('*.stl')):
        m=trimesh.load_mesh(p);pm=orient(m,p.stem);meshes[p.stem]=pm;pm.export(OUT/'stl_print_oriented'/p.name)
        audit.append({'part':p.stem,'watertight':bool(m.is_watertight),'connected_components':len(m.split()),'assembly_bounds_mm':m.bounds.tolist(),'print_size_mm':pm.extents.tolist(),'solid_volume_mm3':float(m.volume),'euler_number':int(m.euler_number)})
    (OUT/'mesh_audit.json').write_text(json.dumps(audit,indent=2))
    rails=validate_rails();tags=audit_tags()
    with zipfile.ZipFile(OLD/'R10_CHASSIS_A2L_PLA.3mf')as z:settings=json.loads(z.read('Metadata/project_settings.config'))
    settings['brim_width']='3';settings['print_settings_id']='ECE445 M02 - A2L PLA 0.20 4 walls';settings['curr_bed_type']='Textured PEI Plate'
    # Remove any device/session hints. Only manufacturing settings are needed.
    for k in list(settings):
        if any(t in k.lower()for t in ['device_id','ip_address','access_code','serial_number','ams_mapping']):settings.pop(k)
    plates={}
    for prefix,name in [('01_','M02_01_CHASSIS_A2L'),('06_','M02_02_TAG_FRAME_A2L')]:
        key=next(k for k in meshes if k.startswith(prefix));m=meshes[key];ss=copy.deepcopy(settings)
        if prefix=='01_':ss['brim_width']='5'
        plates[name]=pack3mf(name,[(key,m,(330-m.extents[0])/2,(320-m.extents[1])/2)],ss)
    entries=[];xx=20;yy=20;rowh=0
    for key,m in meshes.items():
        if key.startswith(('01_','06_')):continue
        w,h=m.extents[:2]
        if xx+w>310:xx=20;yy+=rowh+14;rowh=0
        entries.append((key,m,xx,yy));xx+=w+14;rowh=max(rowh,h)
    plates['M02_03_INTERFACE_PARTS_A2L']=pack3mf('M02_03_INTERFACE_PARTS_A2L',entries,settings)
    for plate,bounds in plates.items():
        for b in bounds:assert b['min'][0]>=3 and b['min'][1]>=3 and b['max'][0]<=327 and b['max'][1]<=317 and b['max'][2]<=325,(plate,b)
    (OUT/'plate_layout.json').write_text(json.dumps(plates,indent=2))
    print(json.dumps({'parts':len(audit),'all_single_watertight':all(x['watertight']and x['connected_components']==1 for x in audit),'rail_checks_pass':all(x['pass']for x in rails),'tag_files':len(tags),'projects':list(plates)},indent=2))
if __name__=='__main__':main()
