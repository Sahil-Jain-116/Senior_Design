"""Make separate, editable A2L plates from verified flat-down meshes."""
import json
from pathlib import Path
from xml.etree import ElementTree as E
import zipfile
import trimesh

P=Path(__file__).resolve().parent
D=P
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
    supported_faces = set()
    if stl.stem == "01_M13_tub":
        # Four flexible arms start 3 mm above the bed. Paint their free
        # undersides only, leaving the narrow clearances around them open.
        arm_count = 0
        clip_count = 0
        for facet in src.facets:
            points = src.triangles[facet].reshape(-1, 3)
            low, high = points.min(axis=0), points.max(axis=0)
            if (src.face_normals[facet[0], 2] < -0.999 and
                    abs(low[2] - 3) < 0.01 and abs(high[2] - 3) < 0.01 and
                    15.7 < high[1] - low[1] < 15.9 and
                    2.3 < high[0] - low[0] < 2.6 and
                    any(abs(low[0] - x) < 0.1 for x in (79.8, 152.6))):
                supported_faces.update(facet)
                arm_count += 1
            # Each board clip has a horizontal 1.8 mm lip over its own seat.
            elif (src.face_normals[facet[0], 2] < -0.999 and
                  abs(low[2] - 54.2) < 0.01 and abs(high[2] - 54.2) < 0.01 and
                  abs(high[0] - low[0] - 1.8) < 0.01 and
                  abs(high[1] - low[1] - 9.7) < 0.01):
                supported_faces.update(facet)
                clip_count += 1
        if arm_count != 4:
            raise ValueError(f"Expected four spring arm undersides, found {arm_count}")
        if clip_count != 4:
            raise ValueError(f"Expected four mainboard clip lips, found {clip_count}")
    offset=src.bounds.mean(axis=0)
    src.apply_translation(-offset)
    title=stl.stem+"_A2L"
    tf=f"1 0 0 0 1 0 0 0 1 165 160 {offset[2]:.6f}"
    template = plate_dir/"M13_lid_SUNLU_PLA2_White.3mf" if stl.stem in ("01_M13_tub","02_M13_flat_lid") else tpl
    with zipfile.ZipFile(template) as z:
        block=z.read("3D/Objects/object_1.model").decode()
        model=E.fromstring(block)
        geom=model.find(".//"+core+"mesh")
        vertices=geom.find(core+"vertices");vertices.clear()
        for x,y,h in src.vertices:E.SubElement(vertices,core+"vertex",x=f"{x:.6f}",y=f"{y:.6f}",z=f"{h:.6f}")
        faces=geom.find(core+"triangles");faces.clear()
        for index, (i, j, k) in enumerate(src.faces):
            face = E.SubElement(faces,core+"triangle",v1=str(i),v2=str(j),v3=str(k))
            if index in supported_faces:
                face.set("paint_supports", "4")
        root=E.fromstring(z.read("3D/3dmodel.model"))
        root.find(".//"+core+"item").set("transform",tf)
        for md in root.findall(core+"metadata"):
            if md.get("name")=="Title":md.text=title
            if md.get("name") in ("CreationDate","ModificationDate"):md.text="2026-11-30"
        cfg=E.fromstring(z.read("Metadata/model_settings.config"))
        for md in cfg.iter("metadata"):
            if md.get("key") in ("name","plater_name"):md.set("value",title)
            if md.get("key")=="source_file":md.set("value",stl.name)
        for el in cfg.iter():
            if "face_count" in el.attrib:el.set("face_count",str(len(src.faces)))
        cfg.find(".//assemble_item").set("transform",tf)
        profile=json.loads(z.read("Metadata/project_settings.config"))
        profile.update(print_settings_id="M13 A2L PLA - 0.24 mm",enable_support="0",
                       brim_type="no_brim",skirt_loops="0",
                       wall_loops="4",sparse_infill_density="15%",sparse_infill_pattern="gyroid",layer_height="0.24")
        if stl.stem == "04_M13_motor_fit_36p75x18p70_tie3":
            profile.update(filament_colour=["#FF0000"])
        if supported_faces:
            calibrated = plate_dir/"M13_SUNLU_Calibrated"/"01_M13_tub_SUNLU_Calibrated.gcode.3mf"
            if calibrated.exists():
                with zipfile.ZipFile(calibrated) as previous:
                    profile = json.loads(previous.read("Metadata/project_settings.config"))
            profile.update(enable_support="1", support_type="normal(manual)", support_style="snug",
                           support_on_build_plate_only="0", support_remove_small_overhang="0")
        if stl.stem == "03_M13_caster_saddle":
            profile.update(layer_height="0.16",print_settings_id="M13 A2L PLA - 0.16 mm caster")
            profile.update(enable_support="1", support_type="normal(auto)", support_style="snug",
                           support_threshold_angle="25", support_on_build_plate_only="1",
                           support_critical_regions_only="0")
        replace={"3D/Objects/object_1.model":xml(model),"3D/3dmodel.model":xml(root),"Metadata/model_settings.config":xml(cfg),
                 "Metadata/project_settings.config":json.dumps(profile,indent=2)}
        with zipfile.ZipFile(plate_dir/(title+".3mf"),"w",zipfile.ZIP_DEFLATED) as output:
            for item in z.namelist():output.writestr(item,replace[item] if item in replace else z.read(item))
if __name__ == "__main__":
    for filename in ["01_M13_tub.stl", "02_M13_flat_lid.stl", "03_M13_caster_saddle.stl", "04_M13_motor_fit_36p75x18p70_tie3.stl"]:
        package(D/filename)
