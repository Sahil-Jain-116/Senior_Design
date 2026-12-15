"""Package current clean meshes using a saved local A2L manufacturing profile."""
from pathlib import Path
import json,zipfile,uuid
import trimesh,numpy as np
from xml.etree import ElementTree as ET
OUT=Path(__file__).parent
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
PROD='http://schemas.microsoft.com/3dmanufacturing/production/2015/06'
ET.register_namespace('',NS);ET.register_namespace('p',PROD)
T=lambda x:'{'+NS+'}'+x
with zipfile.ZipFile(OUT.parent/'vehicle_r10/R10_CHASSIS_A2L_PLA.3mf') as z:
    template={n:z.read(n) for n in ['[Content_Types].xml','_rels/.rels','3D/_rels/3dmodel.model.rels','3D/3dmodel.model','Metadata/model_settings.config','Metadata/project_settings.config']}
layout=json.loads((OUT/'plate_layout.json').read_text())
for name,parts in layout.items():
    meshes=[]
    for p in parts:
        m=trimesh.load_mesh(OUT/'stl_print_oriented'/(p['part']+'.stl'));m.apply_translation(p['min']);meshes.append(m)
    mesh=trimesh.util.concatenate(meshes);center=mesh.bounds.mean(axis=0);mesh.apply_translation(-center)
    root=ET.fromstring(template['3D/3dmodel.model'])
    for md in list(root.findall(T('metadata'))):
        if md.get('name') not in ['Application','BambuStudio:3mfVersion','CreationDate','ModificationDate']:root.remove(md)
    ET.SubElement(root,T('metadata'),{'name':'Title'}).text=name+' | OFFLINE REVIEW'
    transform='1 0 0 0 1 0 0 0 1 '+' '.join(f'{v:.6f}' for v in center)
    root.find(T('build')+'/'+T('item')).set('transform',transform)
    model=ET.Element(T('model'),{'unit':'millimeter'})
    obj=ET.SubElement(ET.SubElement(model,T('resources')),T('object'),{'id':'1','type':'model'})
    me=ET.SubElement(obj,T('mesh'));vs=ET.SubElement(me,T('vertices'));fs=ET.SubElement(me,T('triangles'))
    for v in mesh.vertices:ET.SubElement(vs,T('vertex'),dict(zip(('x','y','z'),(f'{x:.6f}' for x in v))))
    for face in mesh.faces:ET.SubElement(fs,T('triangle'),dict(zip(('v1','v2','v3'),map(str,face))))
    cfg=ET.fromstring(template['Metadata/model_settings.config'])
    for md in cfg.iter('metadata'):
        k=md.get('key','')
        if k=='name':md.set('value',name)
        elif k=='source_file':md.set('value',name+'.3mf')
        elif k.startswith('source_offset_'):md.set('value','0')
        elif k=='plater_name':md.set('value',name)
        if 'face_count' in md.attrib:md.set('face_count',str(len(mesh.faces)))
    for p in cfg.iter('plate'):
        for md in list(p.findall('metadata')):
            if md.get('key') in ['thumbnail_file','thumbnail_no_light_file','top_file','pick_file']:p.remove(md)
    for st in cfg.iter('mesh_stat'):st.set('face_count',str(len(mesh.faces)))
    for a in cfg.iter('assemble_item'):
        if a.get('instance_id') is not None:a.set('transform',transform)
    settings=json.loads(template['Metadata/project_settings.config'])
    settings['brim_width']='5' if '01_CHASSIS' in name else '3'
    settings['print_settings_id']='ECE445 M02 - A2L PLA 0.20 4 walls'
    for k in list(settings):
        if any(t in k.lower() for t in ['device_id','ip_address','access_code','serial_number','ams_mapping']):settings.pop(k)
    with zipfile.ZipFile(OUT/'print_projects'/(name+'.3mf'),'w',zipfile.ZIP_DEFLATED) as z:
        for n in ['[Content_Types].xml','_rels/.rels','3D/_rels/3dmodel.model.rels']:z.writestr(n,template[n])
        for n,v in [('3D/3dmodel.model',root),('3D/Objects/object_1.model',model),('Metadata/model_settings.config',cfg)]:z.writestr(n,ET.tostring(v,encoding='utf-8',xml_declaration=True))
        z.writestr('Metadata/project_settings.config',json.dumps(settings,indent=2))
    print(name, 'separate shells',len(parts),'triangles',len(mesh.faces))
