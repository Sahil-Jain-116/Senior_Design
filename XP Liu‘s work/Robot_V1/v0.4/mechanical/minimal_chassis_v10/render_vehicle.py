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
base=load(cq.importers.importStep(str(D/"chassis.step")).val())
shell=load(cq.importers.importStep(str(D/"shell.step")).val())
pattern=json.loads((P.parent/"vehicle_r10/tag_patterns.json").read_text())
def make_view(mode):
    ren=vtk.vtkRenderer();ren.SetBackground(.95,.96,.95)
    if mode!="shell":
        actor(ren,base,(.67,.73,.71))
    if mode!="base":actor(ren,shell,(.21,.41,.52))
    if mode=="assembly":
        for path in (old/"reference_stl").glob("*.stl"):
            n=path.stem;m=trimesh.load_mesh(path)
            if "REF_TAG" in n:c=(.98,.98,.96)
            elif "WHEEL" in n:c=(.17,.2,.20)
            elif "FIT0450" in n:c=(.72,.55,.27)
            elif "BATTERY" in n:
                c=(.26,.27,.29);m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,0,1],[127,108,0]));m.apply_translation([0,2,0])
            elif "CONVERTER" in n:c=(.7,.68,.66)
            else:c=(.23,.48,.38)
            if "WHEEL" in n or "FIT0450" in n:m.apply_translation([-9 if "_-1" in n else 9,0,0])
            if "REF_TOF" in n or "CAMERA_front" in n:m.apply_translation([0,37,0])
            actor(ren,m,c)
        for id_,cx,cy,u,norm in [(3,67,301,(-1,0),(0,1)),(4,187,301,(-1,0),(0,1)),(0,14,245,(0,-1),(-1,0)),(1,240,245,(0,1),(1,0))]:
            for r,row in enumerate(pattern[id_]["pixels"]):
                for col,v in enumerate(row):
                    if not v:continue
                    pos=np.array([cx,cy])+np.array(u)*(col-4.5)*6.25+np.array(norm)*.05
                    z=36+(4.5-r)*6.25
                    dx,dy=np.abs(u)*3.125+np.abs(norm)*.05
                    actor(ren,meshbox([pos[0]-dx,pos[1]-dy,z-3.125],[pos[0]+dx,pos[1]+dy,z+3.125]),(.065,.075,.08))
    if mode!="shell":
        for path in (old/"stl_assembly").glob("*"):
            if path.name.startswith(("03_","05_")):actor(ren,trimesh.load_mesh(path),(.47,.59,.56))
    cam=ren.GetActiveCamera();cam.SetFocalPoint(127,175,24)
    cam.SetPosition(*( (425,625,340) if mode=="assembly" else (418,-202,341) ))
    cam.SetViewUp(0,0,1);cam.ParallelProjectionOn();cam.SetParallelScale(158 if mode=="assembly" else 166)
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(740,650);win.AddRenderer(ren);win.SetMultiSamples(4);win.Render()
    im=vtk.vtkWindowToImageFilter();im.SetInput(win);im.Update()
    data=vtk_to_numpy(im.GetOutput().GetPointData().GetScalars()).reshape(650,740,-1)
    tile=Image.fromarray(data[::-1,:,:3].copy());win.Finalize();return tile
out=Image.new("RGB",(1950,664),(243,245,243));d=ImageDraw.Draw(out)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",27)
small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
for j,(mode,title,sub) in enumerate([("base","底盘与分体轮座","一体电机、电池和降压模块座"),("shell","可拆车壳","四组滑槽、两侧轮罩、开顶检修"),("assembly","后方装配视图","Tag 黑框 50 mm；硬件为参考包络")]):
    im=make_view(mode).resize((650,571),Image.Resampling.LANCZOS);out.paste(im,(j*650,70))
    d.text((j*650+30,8),title,font=font,fill="#223e49");d.text((j*650+30,46),sub,font=small,fill="#506874")
out.save(D/"M10_vehicle_review.png")

