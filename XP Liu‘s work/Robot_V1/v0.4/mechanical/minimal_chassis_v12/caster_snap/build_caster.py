"""M12 caster saddle and removable fork pins. Assembly coords in mm."""
from pathlib import Path
import math
import cadquery as cq
import trimesh

P = Path(__file__).resolve().parent
V = cq.Vector
VEHICLE = P.parent / "vehicle"
PITCH = 43.5 - 4
FLANGE = .5
Z_SEAT = 6.15
ROOF = 3.
GRIP = FLANGE + ROOF + .18
PIN_T = 1.70
RECEIVER_R = 2.10
STEM_HALF = 1.64
BARB_HALF = 2.36
SPLIT = 1.55
C = (127.,260.)
X_PINS = [C[0]-PITCH/2,C[0]+PITCH/2]

def box(x,X,y,Y,z,Z):
    return cq.Solid.makeBox(X-x,Y-y,Z-z,V(x,y,z))

def cylinder(r,z,Z,x,y):
    return cq.Solid.makeCylinder(r,Z-z,V(x,y,z))

def receiver(x,slot):
    # The right hole allows small pitch errors along X. Tines open across Y.
    a = cylinder(RECEIVER_R,5.9,9.5,x-slot,260)
    if not slot:
        return a
    b = cylinder(RECEIVER_R,5.9,9.5,x+slot,260)
    bridge = box(x-slot,x+slot,260-RECEIVER_R,260+RECEIVER_R,5.9,9.5)
    return a.fuse(b,bridge)

def yz(points,x=-PIN_T/2,X=PIN_T/2):
    wire=cq.Wire.makePolygon([V(x,y,z) for y,z in points],close=True)
    return cq.Solid.extrudeLinear(wire,[],V(X-x,0,0))

def overlap(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())

def read(name):
    return cq.importers.importStep(str(VEHICLE/(name+".step"))).val()

def make_saddle():
    original, = [s for s in read("M12_assembly").Solids() if abs(s.BoundingBox().xlen-64)<.03]
    # Rebuild the two old 4 x 28 mm tie slots before cutting the new receivers.
    part = original
    for left in (104.,146.):
        part=part.fuse(box(left-.08,left+4.08,245.98,274.02,Z_SEAT,Z_SEAT+ROOF))
    return part.cut(receiver(X_PINS[0],0),receiver(X_PINS[1],.35)).clean()

def make_pin():
    # z=0 is the underside of the wheel flange. The two head pads stop here.
    head = yz([(-3.95,-4.25),(3.95,-4.25),(3.95,-.30),(3.65,0),
               (2.38,0),(2.38,-2.92),(-2.38,-2.92),(-2.38,0),(-3.65,0),(-3.95,-.30)])
    # The spring root is recessed into the head, leaving a long, rounded flexure.
    half=[(0,-3.6),(STEM_HALF,-3.6),(STEM_HALF,GRIP),(BARB_HALF,GRIP),
          (BARB_HALF,GRIP+.35),(1.52,GRIP+1.87),(1.42,GRIP+2.02),(0,GRIP+2.02)]
    fork=yz(half).fuse(yz([(-y,z) for y,z in half]))
    slot=box(-2,2,-SPLIT/2,SPLIT/2,-2.32,8)
    root=cq.Solid.makeCylinder(SPLIT/2,4,V(-2,0,-2.32),V(1,0,0))
    return head.fuse(fork).cut(slot,root).clean()

def export_stl(s,name,rotation):
    verts,faces=s.tessellate(.012,.08)
    m=trimesh.Trimesh([v.toTuple() for v in verts],faces)
    m.apply_transform(rotation)
    m.apply_translation(-m.bounds[0])
    dest=P/(name+".stl")
    m.export(dest)
    m=trimesh.load_mesh(dest)
    assert m.is_volume and m.is_watertight and len(m.split())==1

def main():
    seat, pin = make_saddle(),make_pin()
    assert all(s.isValid() and len(s.Solids())==1 for s in (seat,pin))
    # The flange test uses two local pads; the surrounding purchased housing is unmeasured.
    gauge=[cylinder(4,Z_SEAT-FLANGE,Z_SEAT,x,260).cut(cylinder(2,5.4,6.3,x,260)) for x in X_PINS]
    chassis, shell = read("01_M12_chassis"), read("02_M12_full_shell")
    assert overlap(seat,chassis)<1e-4 and overlap(seat,shell)<1e-4
    asm=cq.Assembly(name="M12_caster_snap")
    asm.add(seat,name="saddle",color=cq.Color(.17,.46,.56))
    for index,(x,pad) in enumerate(zip(X_PINS,gauge),1):
        installed=pin.translate((x,260,Z_SEAT-FLANGE))
        assert overlap(installed,seat)<1e-5 and overlap(installed,pad)<1e-5
        # A relaxed shoulder blocks withdrawal through each receiver.
        assert overlap(installed.translate((0,0,-.60)),seat)>.08
        assert overlap(installed.translate((0,0,.25)),pad)>.05
        # Continuous chassis clearance throughout the vertical pin insertion.
        b=installed.BoundingBox()
        envelope=box(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin-18,b.zmax)
        assert overlap(envelope,chassis)<1e-5 and overlap(envelope,shell)<1e-5
        asm.add(installed,name=f"pin_{index}",color=cq.Color(.92,.44,.11))
    # Conservative circular gauge for the compressed tips and shank, and clearance
    # between the prongs when squeezed. These checks do not estimate spring force.
    squeeze=.61
    assert math.hypot(BARB_HALF-squeeze,PIN_T/2)<2
    assert math.hypot(STEM_HALF,PIN_T/2)<2 and SPLIT-2*squeeze>.25
    asm.save(str(P/"M12_caster_snap.step"))
    export_stl(seat,"M12_caster_saddle",trimesh.transformations.rotation_matrix(math.pi,[1,0,0]))
    export_stl(pin,"M12_caster_pin",trimesh.transformations.rotation_matrix(-math.pi/2,[0,1,0]))
    print("Verified pitch",PITCH,"stack",ROOF+FLANGE,"grip",GRIP,"receiver",2*RECEIVER_R)
if __name__=="__main__":
    main()

