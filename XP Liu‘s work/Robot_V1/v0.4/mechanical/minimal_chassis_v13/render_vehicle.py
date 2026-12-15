"""Render the exported parts and the four installed 50 mm fiducials."""
from pathlib import Path
import json
import cadquery as cq
import trimesh
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import vtk
from build_vehicle import ear_tie_reference, mirror, Z_SEAT, FRONT_BOARD_SHIFT, REAR_BOARD_OFFSET
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
P=Path(__file__).resolve().parent;D=P;old=P.parent/"minimal_chassis_v8"
def load(s):
    vs,fs=s.tessellate(.05,.14)
    return trimesh.Trimesh([v.toTuple() for v in vs],fs)
def actor(renderer,m,rgb):
    pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(m.vertices.astype('float32'),deep=True))
    cells=vtk.vtkCellArray()
    cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,len(m.faces)*3+1,3,dtype='int64'),deep=True),numpy_to_vtkIdTypeArray(m.faces.ravel().astype('int64'),deep=True))
    poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.SetPolys(cells)
    mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(poly)
    a=vtk.vtkActor();a.SetMapper(mapper);p=a.GetProperty();p.SetColor(*rgb);p.SetAmbient(.30);p.SetDiffuse(.72);p.SetSpecular(.07)
    renderer.AddActor(a)
def meshbox(lo,hi):
    lo=np.array(lo);hi=np.array(hi);b=trimesh.creation.box(hi-lo);b.apply_translation((hi+lo)/2);return b
base=load(cq.importers.importStep(str(D/"01_M13_tub.step")).val())
lid=load(cq.importers.importStep(str(D/"02_M13_flat_lid.step")).val())
patterns=json.loads((P.parent/"vehicle_r10/tag_patterns.json").read_text())
cards=json.loads((P/"card_bounds.json").read_text())
saddle=load(cq.importers.importStep(str(P/"03_M13_caster_saddle.step")).val())
ball=load(cq.importers.importStep(str(P/"FIT0007_photo_reference.step")).val().translate((127,260,Z_SEAT)))
tie=ear_tie_reference()
ties=[load(tie),load(mirror(tie))]
def render(mode):
    ren=vtk.vtkRenderer();ren.SetBackground(.955,.967,.964)
    if mode not in ("under","caster"):actor(ren,base,(.31,.45,.49))
    if mode in ("front","rear","detail","lifted","under"):
        cover=lid.copy()
        if mode=="lifted":cover.apply_translation([0,0,63])
        actor(ren,cover,(.80,.84,.78))
    actor(ren,saddle,(.93,.55,.21))
    actor(ren,ball,(.66,.69,.72))
    for strap in ties:actor(ren,strap,(.08,.58,.33))
    if mode in ("front","rear","lifted"):
        for f in (old/"reference_stl").glob("*.stl"):
            n=f.stem
            if "REF_TAG" in n:continue
            m=trimesh.load_mesh(f);c=(.25,.48,.39)
            if "WHEEL" in n or "FIT0450" in n:
                m.apply_translation([-9 if "_-1" in n else 9,0,0])
                c=(.17,.19,.19) if "WHEEL" in n else (.77,.55,.27)
            if "BATTERY" in n:
                m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,0,1],[127,108,0]))
                m.apply_translation([0,2,0]);c=(.25,.26,.28)
            if "REF_TOF" in n or "CAMERA_front" in n:m.apply_translation([0,FRONT_BOARD_SHIFT,0])
            if "CAMERA_rear" in n:m.apply_translation(REAR_BOARD_OFFSET)
            actor(ren,m,c)
        for name,(lo,hi) in cards.items():
            actor(ren,meshbox(lo,hi),(.98,.98,.96));center=(np.array(lo)+np.array(hi))/2
            tagid,u,norm={"right":(0,(0,-1),(-1,0)),"left":(1,(0,1),(1,0)),"rear_right":(3,(-1,0),(0,1)),"rear_left":(4,(-1,0),(0,1))}[name]
            for r,row in enumerate(patterns[tagid]["pixels"]):
                for col,v in enumerate(row):
                    if v:
                        pt=center[:2]+np.array(u)*(col-4.5)*8.125+np.array(norm)*1.65
                        z=center[2]+(4.5-r)*8.125
                        dx,dy=np.abs(u)*4.0625+np.abs(norm)*.05
                        actor(ren,meshbox([pt[0]-dx,pt[1]-dy,z-4.0625],[pt[0]+dx,pt[1]+dy,z+4.0625]),(.065,.075,.08))
    cam=ren.GetActiveCamera()
    cam.SetFocalPoint(127,174,48);cam.SetPosition(*((425,625,325) if mode=="rear" else (340,-122,540)))
    cam.SetViewUp(0,0,1);cam.ParallelProjectionOn();cam.SetParallelScale(173)
    if mode=="detail":
        cam.SetFocalPoint(129,38,10);cam.SetPosition(169,-51,43);cam.SetParallelScale(26)
    if mode=="caster":
        cam.SetFocalPoint(127,260,1);cam.SetPosition(134,229,-140);cam.SetViewUp(0,1,0);cam.SetParallelScale(32)
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(800,580);win.AddRenderer(ren);win.SetMultiSamples(4);win.Render()
    im=vtk.vtkWindowToImageFilter();im.SetInput(win);im.Update()
    data=vtk_to_numpy(im.GetOutput().GetPointData().GetScalars()).reshape(580,800,-1)
    tile=Image.fromarray(data[::-1,:,:3].copy());win.Finalize();return tile
out=Image.new("RGB",(1600,655),(244,247,246));draw=ImageDraw.Draw(out)
font=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",26)
for j,(mode,title) in enumerate([("open","One-piece tub   /   lid removed"),("rear","Drop-in lid   /   rear view")]):
    out.paste(render(mode),(j*800,70));draw.text((j*800+28,19),title,font=font,fill="#23404b")
out.save(D/"M13_overview.png")

render("caster").save(D/"FIT0007_mount_preview.png")
