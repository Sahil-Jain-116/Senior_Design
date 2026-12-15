"""Render the exported parts and the four installed 50 mm fiducials."""
from pathlib import Path
import json
import cadquery as cq
import trimesh
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
P=Path(__file__).resolve().parent;D=P/"vehicle";old=P.parent/"minimal_chassis_v8"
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
base=load(cq.importers.importStep(str(D/"01_M11_chassis.step")).val())
lid=load(cq.importers.importStep(str(D/"02_M11_drop_on_lid.step")).val())
patterns=json.loads((P.parent/"vehicle_r10/tag_patterns.json").read_text())
cards=json.loads((D/"card_bounds.json").read_text())
def render(mode):
    ren=vtk.vtkRenderer();ren.SetBackground(.955,.967,.964)
    if mode!="under":actor(ren,base,(.31,.45,.49))
    if mode in ("closed","lifted","under"):
        cover=lid.copy()
        if mode=="lifted":cover.apply_translation([0,0,63])
        actor(ren,cover,(.80,.84,.78))
    if mode in ("closed","lifted"):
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
            if "REF_TOF" in n or "CAMERA_front" in n:m.apply_translation([0,37,0])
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
    if mode!="under":
        for f in (old/"stl_assembly").glob("*.stl"):
            if f.name.startswith(("03_","05_")):actor(ren,trimesh.load_mesh(f),(.52,.61,.57))
    cam=ren.GetActiveCamera();cam.SetFocalPoint(127,176,62 if mode=="lifted" else 46)
    cam.SetPosition(*((425,625,355) if mode!="under" else (360,-205,-310)))
    cam.SetViewUp(0,0,-1 if mode=="under" else 1);cam.ParallelProjectionOn();cam.SetParallelScale(177 if mode=="lifted" else 159)
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(760,630);win.AddRenderer(ren);win.SetMultiSamples(4);win.Render()
    im=vtk.vtkWindowToImageFilter();im.SetInput(win);im.Update()
    data=vtk_to_numpy(im.GetOutput().GetPointData().GetScalars()).reshape(630,760,-1)
    tile=Image.fromarray(data[::-1,:,:3].copy());win.Finalize();return tile
out=Image.new("RGB",(1520,778),(244,247,246));draw=ImageDraw.Draw(out)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",29)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
for j,(mode,title,sub) in enumerate([("closed","盖合 · 车尾视角","四块统一 65 mm 黑框；后角为侧、后两块板共用"),("lifted","竖直提盖","前方两脚随盖提起，Tag、主板与电池座留在底盘")]):
    out.paste(render(mode),(j*760,75));draw.text((j*760+26,11),title,font=font,fill="#23404b")
    draw.text((j*760+26,54),sub,font=small,fill="#506874")
draw.text((26,720),"M11     232 × 263 mm     顶盖上表面距底盘底面 99.8 mm",font=small,fill="#365460")
out.save(D/"M11_review.png")
render("bare").save(D/"M11_chassis_view.png")
