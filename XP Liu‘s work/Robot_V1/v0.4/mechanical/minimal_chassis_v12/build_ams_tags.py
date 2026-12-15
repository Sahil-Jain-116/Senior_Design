"""Generate four uniquely identified, flush, two-material AprilTags per robot."""
import json
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from uuid import uuid4

import cv2
import numpy as np
import trimesh
from shapely.geometry import box
from shapely.ops import unary_union

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
I = "1 0 0 0 1 0 0 0 1"
FILE = "3D/Objects/object_1.model"
CELL = 8.125
ET.register_namespace("", CORE)
ET.register_namespace("p", PROD)

def uid():
    return str(uuid4())

def tag(n):
    return "{" + CORE + "}" + n

def xml(node):
    return ET.tostring(node, encoding="utf-8", xml_declaration=True)

def meta(node, key, value):
    ET.SubElement(node, "metadata", key=key, value=str(value))

def surfaces(pattern):
    cells = [box((c-5)*CELL,(4-r)*CELL,(c-4)*CELL,(5-r)*CELL)
             for r,row in enumerate(pattern) for c,value in enumerate(row) if value]
    black = unary_union(cells)
    for r in range(9):
        for c in range(9):
            a,b = pattern[r][c:c+2]
            d,e = pattern[r+1][c:c+2]
            if a == e and b == d and a != b:
                x,y = (c-4)*CELL,(4-r)*CELL
                black = black.difference(box(x-.2,y-.2,x+.2,y+.2))
    islands = getattr(black,"geoms",[black])
    black_mesh = trimesh.util.concatenate([trimesh.creation.extrude_polygon(p.simplify(1e-7),.6,engine="manifold") for p in islands])
    black_mesh.apply_translation([0,0,2.6])
    blank = trimesh.creation.box([87.25,87.25,3.2])
    blank.apply_translation([0,0,1.6])
    white_mesh = trimesh.boolean.difference([blank,black_mesh],engine="manifold")
    assert all(m.is_watertight and m.is_volume for m in [white_mesh,black_mesh])
    assert np.allclose(black_mesh.bounds[:,:2],[[-32.5,-32.5],[32.5,32.5]])
    assert abs(white_mesh.volume+black_mesh.volume-87.25**2*3.2)<.01
    return white_mesh,black_mesh

def write_part(res, obj_id, mesh):
    obj=ET.SubElement(res,tag("object"),id=str(obj_id),type="model")
    m=ET.SubElement(obj,tag("mesh"))
    vs=ET.SubElement(m,tag("vertices"))
    for x,y,z in mesh.vertices:
        ET.SubElement(vs,tag("vertex"),x=f"{x:.6f}",y=f"{y:.6f}",z=f"{z:.6f}")
    faces=ET.SubElement(m,tag("triangles"))
    for a,b,c in mesh.faces:
        ET.SubElement(faces,tag("triangle"),v1=str(a),v2=str(b),v3=str(c))

def verify_export(path,ids):
    detector=cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11))
    with zipfile.ZipFile(path) as arc:
        res=ET.fromstring(arc.read(FILE)).find(tag("resources"))
        cfg=ET.fromstring(arc.read("Metadata/model_settings.config"))
        for obj,expected in zip(cfg.findall("object"),ids,strict=True):
            white,black=obj.findall("part")
            assert [p.find("metadata[@key='extruder']").get('value') for p in [white,black]]==['1','2']
            mesh=res.find(tag("object")+f"[@id='{black.get('id')}']/"+tag("mesh"))
            verts=np.array([[float(v.get(k)) for k in "xyz"] for v in mesh.find(tag("vertices"))])
            img=np.full((800,800),255,np.uint8)
            for f in mesh.find(tag("triangles")):
                tri=verts[[int(f.get(k)) for k in ("v1","v2","v3")]]
                if np.allclose(tri[:,2],3.2):
                    pts=np.rint(tri[:,:2]*[8,-8]+400).astype("int32")
                    cv2.fillConvexPoly(img,pts,0)
            _,found,_=detector.detectMarkers(img)
            assert found is not None and found.flatten().tolist()==[expected]

patterns={i["id"]:i["pixels"] for i in json.loads((ROOT/"vehicle_r10/tag_patterns.json").read_text())}
layout=json.loads((ROOT/"minimal_chassis_v11/vehicle/tag_layout_proposal.json").read_text())["tags"]
template=next((ROOT/"minimal_chassis_v8/print_base_caster/print_projects").glob("*.3mf"))
dest=OUT/"ams_tags"
dest.mkdir(exist_ok=True)
with zipfile.ZipFile(template) as base:
    for robot in "A":
        rows=sorted((r for r in layout if r["robot"]==robot),key=lambda r:r["id"])
        name=f"M12_robot_{robot}_four_65mm_tags"
        main=ET.fromstring(base.read("3D/3dmodel.model"))
        resources=main.find(tag("resources"));resources.clear()
        build=main.find(tag("build"));build.clear()
        build.set("{"+PROD+"}UUID",uid())
        for md in main.findall(tag("metadata")):
            if md.get("name")=="Title":md.text=name
            elif md.get("name") in ("ModificationDate","CreationDate"):md.text="2026-11-28"
        parts=ET.Element(tag("model"),unit="millimeter")
        meshes=ET.SubElement(parts,tag("resources"))
        cfg=ET.Element("config")
        plate=ET.Element("plate")
        for k,v in [("plater_id",1),("plater_name",name),("locked","false"),("filament_map_mode","Auto For Flush"),("filament_maps","1 2")]:
            meta(plate,k,v)
        for j,row in enumerate(rows):
            oid=str(101+j)
            title=f"{robot} {row['face']} ID {row['id']}"
            obj=ET.SubElement(resources,tag("object"),id=oid,type="model",attrib={"{"+PROD+"}UUID":uid()})
            group=ET.SubElement(obj,tag("components"))
            entry=ET.SubElement(cfg,"object",id=oid)
            meta(entry,"name",title);meta(entry,"extruder",1)
            for i,(color,mesh) in enumerate(zip(("White","Black"),surfaces(patterns[row["id"]]))):
                pid=2*j+i+1
                key=uid()
                write_part(meshes,pid,mesh)
                ET.SubElement(group,tag("component"),objectid=str(pid),transform=I+" 0 0 0",
                              attrib={"{"+PROD+"}path":"/"+FILE,"{"+PROD+"}UUID":key})
                part=ET.SubElement(entry,"part",id=str(pid),subtype="normal_part",uuid=key)
                meta(part,"name",color);meta(part,"extruder",i+1)
                ET.SubElement(part,"mesh_stat",face_count=str(len(mesh.faces)),edges_fixed="0",degenerate_facets="0",facets_removed="0",facets_reversed="0",backwards_edges="0")
            x,y=107+(j%2)*98,105+(j//2)*98
            ET.SubElement(build,tag("item"),objectid=oid,transform=f"{I} {x} {y} 0",printable="1",attrib={"{"+PROD+"}UUID":uid()})
            inst=ET.SubElement(plate,"model_instance");meta(inst,"object_id",oid);meta(inst,"instance_id",0);meta(inst,"identify_id",101+j)
        cfg.append(plate)
        settings=json.loads(base.read("Metadata/project_settings.config"))
        for k,v in list(settings.items()):
            if isinstance(v,list) and len(v)==1 and (k.startswith("filament_") or k.startswith("nozzle_temperature") or k.startswith("bed_temperature") or k.startswith("cool_plate_temp") or k.startswith("hot_plate_temp") or k.startswith("textured_plate_temp") or k.startswith("eng_plate_temp") or k in ("default_filament_profile","temperature_vitrification")):
                settings[k]=v*2
        settings.update(filament_colour=["#FFFFFF","#000000"],filament_multi_colour=["#FFFFFF","#000000"],
                        filament_map=["1","2"],filament_self_index=["1","2"],enable_prime_tower="1",
                        flush_volumes_matrix=["0","250","650","0"],flush_volumes_vector=["140","140"]*2,
                        print_settings_id="M12 flush tags - A2L PLA 0.20",enable_support="0",brim_type="no_brim",skirt_loops="0")
        out=dest/(name+".3mf")
        with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as archive:
            for f in ("[Content_Types].xml","_rels/.rels","3D/_rels/3dmodel.model.rels"):archive.writestr(f,base.read(f))
            for f,node in [("3D/3dmodel.model",main),(FILE,parts),("Metadata/model_settings.config",cfg)]:archive.writestr(f,xml(node))
            archive.writestr("Metadata/project_settings.config",json.dumps(settings,indent=2))
        verify_export(out,[r["id"] for r in rows])
        print(out.name,[r["id"] for r in rows])


