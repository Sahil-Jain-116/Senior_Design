"""Bottom-entry M12 caster adapter. All dimensions are in vehicle coordinates, mm."""
from pathlib import Path
import math
import sys
import cadquery as cq
import trimesh

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent / "caster_snap"))
from build_caster import box, cylinder, receiver, overlap, read, make_pin, X_PINS, Z_SEAT, FLANGE

V = cq.Vector
Y0, Y1 = 246.45, 272.55
STATIONS = (250.3, 268.7)
PIN_X, PIN_Y = 103.85, STATIONS[1]
BOTTOM, TOP = -3.4, 9.15
PIN_LAND = -.40
KEY_BOTTOM, KEY_TOP = 3.30, 7.10
AXIS = (127, 259.5, 0)


def prism(points, direction):
    wire = cq.Wire.makePolygon([V(*p) for p in points], close=True)
    return cq.Solid.extrudeLinear(wire, [], V(*direction))


def opposite(s):
    return s.rotate(AXIS, (127, 259.5, 1), 180)


def pin_hole():
    return box(PIN_X-2.02, PIN_X+2.02, PIN_Y-1.40, PIN_Y+1.40, BOTTOM-1, TOP+1)


def side():
    # Only the narrow upright passes through the opening. The wide sole stays below it.
    outline = [(100.45,Y0),(107.35,Y0),(107.35,253.85),(102.50,258.70),
               (102.50,260.30),(107.35,265.15),(107.35,Y1),(100.45,Y1)]
    wall = prism([(x,y,BOTTOM) for x,y in outline], (0,0,TOP-BOTTOM))
    sole = [(Y0,BOTTOM),(Y1,BOTTOM),(Y1,0),(265.15,0),(264.80,-.35),
            (254.20,-.35),(253.85,0),(Y0,0)]
    foot = prism([(93.5,y,z) for y,z in sole], (9.0,0,0))
    return wall.fuse(foot).clean()


def adapter():
    a = side()
    roof = box(100.45,153.55,Y0,Y1,Z_SEAT,TOP)
    s = roof.fuse(a, opposite(a))
    for y in STATIONS:
        channel = box(99.0,106.98,y-3.12,y+3.12,KEY_BOTTOM-.27,KEY_TOP+.27)
        s = s.cut(channel,opposite(channel))
    h = pin_hole()
    lug_clearances = [cylinder(5.4,BOTTOM-1,Z_SEAT,x,260) for x in X_PINS]
    body_clearance = cylinder(19.5,BOTTOM-1,Z_SEAT,127,260)
    # Finger access from the wheel side. The snap tips end above the bottom of the sole.
    release = box(100.70,109.5,PIN_Y-3.2,PIN_Y+3.2,BOTTOM-1,PIN_LAND)
    return s.cut(h,opposite(h),release,opposite(release),receiver(X_PINS[0],0),receiver(X_PINS[1],.35),
                 body_clearance,*lug_clearances).clean()


def side_key():
    # The two broad fingers run above the existing deck, inside both upright slots.
    web = box(94.0,99.98,STATIONS[0]-2.82,STATIONS[1]+2.82,KEY_BOTTOM,KEY_TOP)
    for y in STATIONS:
        outline = [(99.4,y-2.82),(105.96,y-2.82),(106.68,y-2.10),
                   (106.68,y+2.10),(105.96,y+2.82),(99.4,y+2.82)]
        web = web.fuse(prism([(x,v,KEY_BOTTOM) for x,v in outline],(0,0,KEY_TOP-KEY_BOTTOM)))
    return web.cut(pin_hole()).clean()


def lock_pin():
    # The solid upper shank locks the slider. Only the lower end flexes during insertion.
    shoulder = PIN_LAND-.22
    half = [(0,TOP+.20),(1.70,TOP+.20),(1.70,shoulder),(2.70,shoulder),
            (2.70,shoulder-.32),(1.57,shoulder-1.90),(0,shoulder-1.90)]
    shape = half + [(-x,z) for x,z in reversed(half) if x]
    w = 2.20
    pin = prism([(PIN_X+x,PIN_Y-w/2,z) for x,z in shape],(0,w,0))
    head = box(PIN_X-3.60,PIN_X+3.60,PIN_Y-w/2,PIN_Y+w/2,TOP+.20,TOP+2.10)
    slot = box(PIN_X-.86,PIN_X+.86,PIN_Y-2,PIN_Y+2,-8,5.2)
    relief = cq.Solid.makeCylinder(.86,4,V(PIN_X,PIN_Y-2,5.2),V(0,1,0))
    return pin.fuse(head).cut(slot,relief).clean()


def mesh(s, name, axis, angle):
    v,f = s.tessellate(.012,.08)
    m = trimesh.Trimesh([p.toTuple() for p in v], f)
    m.apply_transform(trimesh.transformations.rotation_matrix(angle,axis))
    m.apply_translation(-m.bounds[0])
    dest = P/(name+".stl")
    m.export(dest)
    check = trimesh.load_mesh(dest)
    assert check.is_volume and check.is_watertight and len(check.split()) == 1


def main():
    plate, key, pin = adapter(), side_key(), lock_pin()
    chassis = read("01_M12_chassis")
    shell = read("02_M12_full_shell")
    # Clip the inspection window only after loading the original chassis.
    deck = chassis.intersect(box(80,174,230,290,-15,30))
    keys, pins = [key,opposite(key)], [pin,opposite(pin)]
    flange_pads = [cylinder(4, Z_SEAT-FLANGE,Z_SEAT,x,260).cut(
                   cylinder(2,5,7,x,260)) for x in X_PINS]
    wheel_pins = [make_pin().translate((x,260,Z_SEAT-FLANGE)) for x in X_PINS]
    assembly = [plate,*keys,*pins,*wheel_pins]
    for i,s in enumerate(assembly):
        assert s.isValid() and len(s.Solids()) == 1
        for other in [deck,shell,*flange_pads,*assembly[:i]]:
            assert overlap(s,other)<1e-5, ("installed",i,overlap(s,other))

    # Full insertion envelopes above the sole lie inside the existing opening.
    opening = box(100.45,153.55,Y0,Y1,-20,TOP)
    assert overlap(opening,deck)<1e-5 and overlap(opening,shell)<1e-5
    # Four separate bearing patches obstruct upward load even with BOTH keys removed.
    for y in (Y0,265.15):
        pad = box(93.5,100,y,y+7.4,-.15,0)
        for a in (pad,opposite(pad)):
            assert abs(a.intersect(plate).Volume()-a.Volume()) < 1e-5
            assert abs(overlap(a.translate((0,0,.15)),deck)-a.Volume()) < 1e-5
    for axis in [(1,0,0),(0,1,0)]:
        for angle in (-1,1):
            assert overlap(plate.rotate(AXIS,tuple(a+b for a,b in zip(AXIS,axis)),angle),deck)>1
    for k,p,direction in zip(keys,pins,(-1,1)):
        # Slide the comb inward from the side on top of the chassis.
        for distance in (0,2,4,7,10,14):
            moved = k.translate((distance*direction,0,0))
            assert all(overlap(moved,s)<1e-5 for s in [plate,deck,shell,*wheel_pins,*flange_pads])
        assert overlap(k.translate((0,0,-.55)),deck)>4
        assert overlap(k.translate((direction*.65,0,0)),p)>.05
        assert overlap(p.translate((0,0,.58)),plate)>.05
        assert overlap(p.translate((0,0,-.50)),plate)>.05
        assert overlap(plate.translate((0,0,-.60)),k)>1
        # Gauge the entire vertical push with the two tapered tips compressed.
        x,y = (PIN_X,PIN_Y) if direction==-1 else (254-PIN_X,519-PIN_Y)
        path = box(x-1.96,x+1.96,y-1.10,y+1.10,BOTTOM-2.2,TOP+23)
        assert all(overlap(path,s)<1e-5 for s in [deck,shell,plate,k,*wheel_pins])
    assert 2.70-.76 < 2.02 and 1.72-2*.76 > .15
    asm = cq.Assembly(name="M12_bottom_entry_caster")
    for part,name,color in zip(assembly,
        ["adapter","left_key","right_key","left_pin","right_pin","wheel_pin_L","wheel_pin_R"],
        [(.13,.42,.55),(.94,.52,.10),(.94,.52,.10),(.35,.70,.36),(.35,.70,.36),(.53,.55,.58),(.53,.55,.58)]):
        asm.add(part,name=name,color=cq.Color(*color))
    asm.save(str(P/"M12_bottom_entry_caster.step"))
    mesh(plate,"M12_underplate",(1,0,0),math.pi/2)
    mesh(key,"M12_side_key",(1,0,0),0)
    mesh(pin,"M12_lock_pin",(1,0,0),math.pi/2)
    print("Four underside pads, two identical side keys and two identical lock pins verified.")


if __name__ == "__main__":
    main()
