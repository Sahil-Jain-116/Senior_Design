"""Make separate, editable A2L plates from verified flat-down meshes."""
import json
from pathlib import Path
from xml.etree import ElementTree as E
import zipfile
import trimesh

P=Path(__file__).resolve().parent
D=P/"vehicle"
plate_dir=D/"print"
plate_dir.mkdir(exist_ok=True)
tpl=next((P.parent/"minimal_chassis_v8/print_base_caster/print_projects").glob("*.3mf"))
core="{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
E.register_namespace("",core[1:-1])
E.register_namespace("p","http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
def xml(n):return E.tostring(n,encoding="utf-8",xml_declaration=True)
def package(stl):
    src=trimesh.load_mesh(stl)
    assert src.is_volume and src.is_watertight
    offset=src.bounds.mean(axis=0)
    src.apply_translation(-offset)
    title=stl.stem+"_A2L"
    tf=f"1 0 0 0 1 0 0 0 1 165 160 {offset[2]:.6f}"
    with zipfile.ZipFile(tpl) as z:
        block=z.read("3D/Objects/object_1.model").decode()
        model=E.fromstring(block)
        geom=model.find(".//"+core+"mesh")
        vertices=geom.find(core+"vertices");vertices.clear()
        for x,y,h in src.vertices:E.SubElement(vertices,core+"vertex",x=f"{x:.6f}",y=f"{y:.6f}",z=f"{h:.6f}")
        faces=geom.find(core+"triangles");faces.clear()
        for i,j,k in src.faces:E.SubElement(faces,core+"triangle",v1=str(i),v2=str(j),v3=str(k))
        root=E.fromstring(z.read("3D/3dmodel.model"))
        root.find(".//"+core+"item").set("transform",tf)
        for md in root.findall(core+"metadata"):
            if md.get("name")=="Title":md.text=title
            if md.get("name") in ("CreationDate","ModificationDate"):md.text="2026-11-25"
        cfg=E.fromstring(z.read("Metadata/model_settings.config"))
        for md in cfg.iter("metadata"):
            if md.get("key") in ("name","plater_name"):md.set("value",title)
            if md.get("key")=="source_file":md.set("value",stl.name)
        for el in cfg.iter():
            if "face_count" in el.attrib:el.set("face_count",str(len(src.faces)))
        cfg.find(".//assemble_item").set("transform",tf)
        profile=json.loads(z.read("Metadata/project_settings.config"))
        profile.update(print_settings_id="M11 A2L PLA - 0.20 mm structural",enable_support="0",
                       brim_type="outer_only",brim_width="5",brim_object_gap="0.1",
                       wall_loops="4",sparse_infill_density="15%",sparse_infill_pattern="gyroid",layer_height="0.2")
        if "chassis" in title:
            profile.update(enable_support="1",support_type="tree(auto)",support_on_build_plate_only="1",
                           support_threshold_angle="30",support_top_z_distance="0.2")
        replace={"3D/Objects/object_1.model":xml(model),"3D/3dmodel.model":xml(root),"Metadata/model_settings.config":xml(cfg),
                 "Metadata/project_settings.config":json.dumps(profile,indent=2)}
        with zipfile.ZipFile(plate_dir/(title+".3mf"),"w",zipfile.ZIP_DEFLATED) as output:
            for item in z.namelist():output.writestr(item,replace[item] if item in replace else z.read(item))
for filename in ["01_M11_chassis.stl","02_M11_drop_on_lid.stl"]:package(D/filename)



