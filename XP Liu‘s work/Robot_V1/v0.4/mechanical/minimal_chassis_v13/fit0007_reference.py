"""Reconstructed external fit reference, not a manufacturer CAD file.
The physical caster photo and https://dfimg.dfrobot.com/enshop/FIT0007_Back_03.jpg
show four straight tangents and small rounded tips around the mounting holes.
The side profile is estimated from https://www.dfrobot.com.cn/image/data/FIT0007/mec1.png.
Manufacturer dimensions: 40 mm pitch, 4 mm holes, 1 mm stamped steel, 15 mm ball,
20 mm overall in the side photo. The flange outline and cup meridian are estimates;
the hole spacing scales the photos. Internal bearings are not represented.
"""
from pathlib import Path
import cadquery as cq

P=Path(__file__).resolve().parent
# Photo-derived dimensions. The two hole centers are the scale datum.
HALF_PITCH=20.
RIM_RADIUS=16.45
EAR_RADIUS=4.68

def flange_outline(clearance=0., ear_offset=HALF_PITCH):
    """Parallel offset of the four straight flanks and the rounded ends."""
    r,e=RIM_RADIUS+clearance,EAR_RADIUS+clearance
    nx=(r-e)/ear_offset
    ny=(1-nx**2)**.5
    x,y=r*nx,r*ny
    u,v=ear_offset+e*nx,e*ny
    return (cq.Workplane("XY").moveTo(x,y).threePointArc((0,r),(-x,y))
            .lineTo(-u,v).threePointArc((-ear_offset-e,0),(-u,-v))
            .lineTo(-x,-y).threePointArc((0,-r),(x,-y))
            .lineTo(u,-v).threePointArc((ear_offset+e,0),(u,v)).close())

def fit0007():
    rim=flange_outline().extrude(-1).val()
    for x in (-20,20):
        rim=rim.cut(cq.Solid.makeCylinder(2,2,cq.Vector(x,0,-1.5)))
    meridian=[(0,-1),(15.7,-1),(15.5,-1.6),(15.1,-2.2),(14.95,-3.0),
              (14.9,-9.8),(14.1,-11.4),(12.2,-13),(11.1,-14.4),
              (10.5,-15),(8.6,-15.5),(0,-15.5)]
    cup=cq.Workplane("XZ").polyline(meridian).close().revolve().val()
    ball=cq.Solid.makeSphere(7.5,cq.Vector(0,0,-12.5),angleDegrees1=-90)
    return rim.fuse(cup,ball).clean()

if __name__=="__main__":
    body=fit0007()
    assert len(body.Solids())==1 and body.isValid()
    cq.exporters.export(body,str(P/"FIT0007_photo_reference.step"))
