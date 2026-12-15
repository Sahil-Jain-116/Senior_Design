"""Package independent positioned instances with the A2L profile from the first fit print."""
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as E
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED
import trimesh

P=Path(__file__).resolve().parent
castle=P.parent.parent/"caster_snap"
objects=[(P/"UWB_end_channels_v2.stl",122,156),(castle/"M12_caster_saddle.stl",180,160),
         (castle/"M12_caster_pin.stl",166,125),(castle/"M12_caster_pin.stl",187,125)]
core="{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
prod="{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
E.register_namespace("",core[1:-1])
E.register_namespace("p",prod[1:-1])
title="M12_UWB_v2_and_caster"
def meta(node,key,value):
    child=node.find(f"metadata[@key='{key}']")
    if child is None:child=E.SubElement(node,"metadata",key=key)
    child.set("value",str(value))
with ZipFile(P.parent/"long_channel/UWB_channel_v1_A2L.3mf") as z:
    paths=["3D/3dmodel.model","3D/Objects/object_1.model","Metadata/model_settings.config"]
    model,parts,cfg=[E.fromstring(z.read(n)) for n in paths]
    res=model.find(core+"resources");build=model.find(core+"build");geom=parts.find(core+"resources")
    plate=cfg.find("plate");asm=cfg.find("assemble")
    original=[deepcopy(n) for n in [res[0],build[0],geom[0],cfg.find("object"),plate.find("model_instance"),asm[0]]]
    res.clear();build.clear();geom.clear();asm.clear()
    cfg.remove(cfg.find("object"));plate.remove(plate.find("model_instance"))
    meta(plate,"plater_name",title)
    for el in model.findall(core+"metadata"):
        if el.get("name")=="Title":el.text=title
        if el.get("name") in ("CreationDate","ModificationDate"):el.text="2026-11-30"
    for i,(file,x,y) in enumerate(objects):
        r,it,g,st,inst,assembly=[deepcopy(n) for n in original]
        gid=str(i*2+1);oid=str(i*2+2);label=file.stem if i<2 else f"M12_caster_pin_{i-1}"
        mesh=trimesh.load_mesh(file);center=mesh.bounds.mean(axis=0);mesh.apply_translation(-center)
        tf=f"1 0 0 0 1 0 0 0 1 {x} {y} {center[2]:.6f}"
        r.set("id",oid);g.set("id",gid);it.set("objectid",oid);it.set("transform",tf)
        comp=r.find(".//"+core+"component");comp.set("objectid",gid)
        for n in (r,g,comp,it):n.set(prod+"UUID",str(uuid4()))
        verts=g.find(".//"+core+"vertices");faces=g.find(".//"+core+"triangles");verts.clear();faces.clear()
        for a,b,c in mesh.vertices:E.SubElement(verts,core+"vertex",x=f"{a:.6f}",y=f"{b:.6f}",z=f"{c:.6f}")
        for a,b,c in mesh.faces:E.SubElement(faces,core+"triangle",v1=str(a),v2=str(b),v3=str(c))
        st.set("id",oid); meta(st,"name",label)
        if i >= 2:
            meta(st,"enable_support","0")
        if i:
            meta(st,"brim_type","no_brim")
        part=st.find("part");part.set("id",gid);part.set("uuid",str(uuid4()));meta(part,"name",label);meta(part,"source_file",file.name)
        for n in st.iter():
            if "face_count" in n.attrib:n.set("face_count",str(len(mesh.faces)))
        meta(inst,"object_id",oid);meta(inst,"identify_id",801+i)
        assembly.set("object_id",oid);assembly.set("transform",tf)
        res.append(r);build.append(it);geom.append(g);cfg.insert(i,st);plate.append(inst);asm.append(assembly)
    replaced={n:E.tostring(doc,encoding="utf-8",xml_declaration=True) for n,doc in zip(paths,(model,parts,cfg))}
    with ZipFile(P/(title+".3mf"),"w",ZIP_DEFLATED) as out:
        for n in z.namelist():out.writestr(n,replaced.get(n,z.read(n)))
