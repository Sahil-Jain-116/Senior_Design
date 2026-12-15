"""Inspect the unmodified manufacturer's FIT0450 STEP reference."""
from pathlib import Path
import json, hashlib
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

OUT=Path(__file__).parent
path=OUT/'sources/FIT0450_official/FIT0450.STEP'
shape=cq.importers.importStep(str(path)).val()
def bb(s):
    b=s.BoundingBox()
    return {k:round(getattr(b,k),5) for k in ['xmin','xmax','ymin','ymax','zmin','zmax','xlen','ylen','zlen']}
report={'source_url':'https://wiki.dfrobot.com/fit0450','download_url':'https://dfimg.dfrobot.com/wiki/19292/FIT0450_tt-motor-with-encoder_stpfile_v1.zip','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bbox':bb(shape),'solids':[],'cylinders':[],'large_planes':[]}
for i,solid in enumerate(shape.Solids()):
    report['solids'].append({'id':i,'bbox':bb(solid),'volume':solid.Volume(),'valid':solid.isValid()})
    for face in solid.Faces():
        a=BRepAdaptor_Surface(face.wrapped)
        if a.GetType()==GeomAbs_Cylinder:
            cy=a.Cylinder();loc=cy.Location();axis=cy.Axis().Direction()
            report['cylinders'].append({'solid':i,'r':round(cy.Radius(),5),'axis':[round(axis.X(),5),round(axis.Y(),5),round(axis.Z(),5)],'origin':[round(loc.X(),5),round(loc.Y(),5),round(loc.Z(),5)],'face_bbox':bb(face),'area':round(face.Area(),3)})
        if a.GetType()==GeomAbs_Plane and face.Area()>60:
            p=a.Plane();n=p.Axis().Direction()
            report['large_planes'].append({'solid':i,'area':round(face.Area(),3),'normal':[round(n.X(),5),round(n.Y(),5),round(n.Z(),5)],'bbox':bb(face)})
(OUT/'motor_model_audit.json').write_text(json.dumps(report,indent=2))
fig=plt.figure(figsize=(13,8));ax=fig.add_subplot(111,projection='3d')
palette=['#e8b923','#7e8a99','#a2b2be','#333333','#42a268','#c4c4c4']
for i,solid in enumerate(shape.Solids()):
    verts,faces=solid.tessellate(.15)
    v=np.array([p.toTuple() for p in verts]);t=v[np.array(faces)]
    ax.add_collection3d(Poly3DCollection(t,facecolors=palette[i%len(palette)],edgecolors='none',alpha=1))
b=shape.BoundingBox();ax.set(xlim=(b.xmin-5,b.xmax+5),ylim=(b.ymin-5,b.ymax+5),zlim=(b.zmin-5,b.zmax+5),xlabel='Vendor X (mm)',ylabel='Vendor Y (mm)',zlabel='Vendor Z (mm)')
ax.set_box_aspect([b.xlen,b.ylen,b.zlen]);ax.view_init(elev=22,azim=-55)
fig.suptitle('FIT0450 | manufacturer STEP reference | unmodified',fontsize=16,weight='bold')
fig.text(.07,.05,f'{len(shape.Solids())} solids | Bounding box {b.xlen:.2f} x {b.ylen:.2f} x {b.zlen:.2f} mm\nVendor CAD is a nominal reference; shipped version, wires and wheel hub require fit check.',fontsize=11)
fig.savefig(OUT/'motor_official_preview.png',dpi=150)
print(json.dumps({'bbox':report['bbox'],'solids':report['solids'],'cylinders':[x for x in report['cylinders'] if 2.3<x['r']<3.2]},indent=2))
