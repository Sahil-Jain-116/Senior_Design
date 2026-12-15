"""M13 upright tub, drop-in cover and bottom-entry caster saddle, in vehicle mm."""
from pathlib import Path
from fit0007_reference import HALF_PITCH, flange_outline
import json
import sys
import cadquery as cq
import trimesh
from shapely.geometry import Polygon

P = Path(__file__).resolve().parent
M12 = P.parent / "minimal_chassis_v12"
M11 = P.parent / "minimal_chassis_v11" / "vehicle"
sys.path.insert(0, str(M12 / "caster_snap"))
from build_caster import box, cylinder, Z_SEAT

V = cq.Vector
OUTLINE = Polygon([(53,42),(201,42),(243,88),(243,305),(11,305),(11,88)])
SEAT, RIM = 94.5, 97.5
FRONT_BOARD_SHIFT = 37.15
# The nearest points are the inner Tag-post corners, 1.125 mm to either side.
REAR_BOARD_OFFSET = (0,299.15-(3**2-1.125**2)**.5-302,1.0)
# Crop the print-proven M12 parts at the top of its 3 mm deck, excluding the old lock ears.
M12_CRADLES = ((79,109.4,45,51,3,32),(111,143,45,51,3,20),
               (144.6,175,45,51,3,32),(111,143,296,302,3,14))
POWER_BAYS = ((108,146,92.2,127.8),(101.4,152.6,193.5,226.5))
CORNER_WIDTH = 9.5
SIDE_TAG_Y = 255.375


def prism(points, vector):
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(*p) for p in points], close=True), [], V(*vector))


def panel(offset, z, top):
    coords = list(OUTLINE.buffer(offset, join_style=2).exterior.coords)[:-1]
    return prism([(x,y,z) for x,y in coords], (0,0,top-z))


def mirror(s):
    return s.mirror("YZ", (127,0,0))


def portals(a,b,z,top):
    # Sloping lintels keep the previous clear rectangle and end with a 4 mm bridge.
    d = (b-a-4)/2
    return [(a,z),(b,z),(b,top),(b-d,top+d),(a+d,top+d),(a,top)]


def tag_locations(shape):
    # Local X runs along the card. Local Y points out of the enclosure.
    rear = shape.translate((60.875,306.45,0))
    side = shape.rotate((0,0,0),(0,0,1),90).translate((9.55,SIDE_TAG_Y,0))
    return (rear,side,mirror(rear),mirror(side))


def tag_frames():
    # Flat lips on all four sides. The removable upper rail travels with the lid.
    post = box(-49,-42.15,-7.3,0,0,SEAT)
    frame = post.fuse(post.mirror("YZ"),box(-49,49,-7.3,0,0,5.1),
                      box(-49,49,-7.3,-4.7,0,8.2))
    frames = tag_locations(frame)
    center = box(102.9,151.1,301.9,306.45,0,SEAT)
    sight = prism([(x,301.8,z) for x,z in portals(109.5,144.5,14,53.5)],(0,5,0))
    # The two intersecting card channels are cut from this square blank with the other guides.
    corner = box(9.55,9.55+CORNER_WIDTH,306.45-CORNER_WIDTH,306.45,0,SEAT)
    return center.cut(sight).fuse(corner,mirror(corner),*frames)


def card_bounds():
    blank = box(-43.625,43.625,-4.55,-1.35,3.15,90.4)
    result = {}
    for name,card in zip(("rear_right","right","rear_left","left"),tag_locations(blank)):
        b=card.BoundingBox()
        result[name]=[[round(v,3) for v in (b.xmin,b.ymin,b.zmin)],
                      [round(v,3) for v in (b.xmax,b.ymax,b.zmax)]]
    return result


def sensor_cradles():
    donor=cq.importers.importStep(str(M12/"vehicle/01_M12_chassis.step")).val()
    return [donor.intersect(box(*bounds)).translate(
        REAR_BOARD_OFFSET if i==3 else (0,.15,0)) for i,bounds in enumerate(M12_CRADLES)]


def board_clip(front):
    # One seat, one ramp and a continuous end stop above the existing flexible post.
    y,Y=(157.3,167) if front else (271,280.7)
    lip_z=52+2.2
    profile=[(55.2,49),(65,49),(65,52),(56.7,52),(56.7,lip_z),
             (58.5,lip_z),(58.5,lip_z+1),(56.1,lip_z+3.4),(55.2,lip_z+3.4)]
    cap=prism([(x,y,z) for x,z in profile],(0,Y-y,0))
    cy=162 if front else 275
    cx=61+33*3/42 if front else 61
    def section(a,b,c,d,z):
        return cq.Wire.makePolygon([V(u,v,z) for u,v in ((a,c),(b,c),(b,d),(a,d))],close=True)
    root=cq.Solid.makeLoft([section(cx-4,cx+4,cy-4,cy+4,42),section(55.2,65,y,Y,49)],True)
    end=(y,158.7) if front else (279.3,Y)
    return root.fuse(cap,box(55.2,65,*end,49,53.4)).clean()


UWB_BOARD_X = 25.0  # Outboard face of the left board; mirror the right mount.
UWB_BOARD_Y = 278.6  # Keep the full rear Tag window open behind the upper jaws.

def uwb_cradle():
    # Each ledge grows from the floor. The gap between them is open to the deck
    # and the inboard side, including below the downward-projecting cable.
    x,y=UWB_BOARD_X,UWB_BOARD_Y
    near,far=y-16.215,y+16.215
    jaws=[]
    for a,b in ((near-1.5,y-12),(y+12,far+1.5)):
        jaws.append(prism([(u,a,z) for u,z in
                    ((x-2,0),(x+6.6,0),(x+3.6,18),(x+3.6,36.4),(x-2,36.4))],(0,b-a,0)))
    heel=box(x-2,x+3.6,far,300.8,0,4.8)
    groove=prism([(u,near,z) for u,z in ((x-.1,30),(x+1.7,30),(x+1.7,35.9),
                 (x+2.2,36.4),(x+2.2,38),(x-.6,38),(x-.6,36.4),(x-.1,35.9))],(0,far-near,0))
    return jaws[0].fuse(jaws[1],heel).cut(groove).clean()


def lid_guides(pockets=False):
    pieces=[]
    for x,y,angle in ((65.5,45.05,0),(13.98,148,90),(16.65,299.35,0)):
        if pockets:
            # Allow pitch error along the long dimension of each pair.
            guide=cq.Workplane("XY",origin=(x,y,SEAT-3.7)).slot2D(3.85,3.04,angle).extrude(3.8).val()
        else:
            guide=cylinder(1.4,SEAT-2.55,SEAT+.05,x,y).fuse(
                cq.Solid.makeCone(.85,1.4,.65,V(x,y,SEAT-3.2),V(0,0,1)))
        pieces.extend((guide,mirror(guide)))
    return pieces


def tub_wall():
    # Carry the same inner face through the rim along all six sides.
    wall = panel(1.45,0,RIM).cut(panel(-.15,-1,RIM+1))
    cuts = []
    for x in (60.875,193.125):
        cuts.append(box(x-46.75,x+46.75,304.2,309,3.15,100))
    for x in (8,242):
        cuts.append(box(x,x+4,SIDE_TAG_Y-46.75,SIDE_TAG_Y+46.75,3.15,100))
    for left,right,bottom,top in [(82.8,105.6,18.5,41.5),(112.8,141.2,14.5,57.5),
                                   (148.4,171.2,18.5,41.5)]:
        cuts.append(prism([(x,38,z) for x,z in portals(left,right,bottom,top)],(0,6,0)))
    cuts.append(prism([(x,303,z) for x,z in portals(109.5,144.5,14,53.5)],(0,6,0)))
    cuts.append(prism([(241,y,z) for y,z in portals(171.5,192.5,50.5,68.5)],(5,0,0)))
    for x in (8,241):
        cuts.append(box(x,x+5,175,189,18,42))
    wall = wall.cut(*cuts)
    # Small tapered landings locate the flat cover at the front and mid-side walls.
    # Existing rear Tag posts also carry the cover. The interrupted rim clears the cards.
    pad=prism([(0,-.25,82.65),(0,0,82.65),(0,5.65,88.3),(0,5.65,SEAT),(0,-.25,SEAT)],(15,0,0))
    side_pad=pad.rotate((0,0,0),(0,0,1),-90).translate((11.15,155.5,0))
    wall=wall.fuse(pad.translate((58,42.15,0)),pad.translate((181,42.15,0)),
                   side_pad,mirror(side_pad),tag_frames())
    return wall.cut(*lid_guides(pockets=True))


def tie_slots():
    return [box(x-2.25,x+2.25,y-1.45,y+1.45,-6,6)
            for x in (91.8,162.2) for y in (251,269)]


def deck_ribs():
    rail=box(72.4,76,41.8,299.6,0,6.4)
    cross=box(10.8,243.2,160,163.6,0,6.4)
    return rail.fuse(mirror(rail),cross).clean()


def motor_stop_blocks():
    pieces = []
    for x,seat in ((58,7.5),(196,7.3)):
        # The open-top centre slot clears the front boss during insertion.
        pieces.extend((box(x-9,x+9,110.75,113.10,3,seat),
                       box(x-9,x+9,110.75,112.35,seat,seat+8),
                       box(x-11.5,x+11.5,149.35,152.5,3,seat-.45)))
        for a,b in ((-9,-2),(2,9)):
            pieces.append(box(x+a,x+b,110.75,112.35,seat+8,seat+12))
    return pieces


def motor_front_fit_pads():
    # One plane across the motor-facing surface, interrupted only by the boss slot.
    pads=[]
    for x,seat in ((58,7.5),(196,7.3)):
        pads.append(box(x-9,x+9,112.35,113.10,seat,seat+8))
        for a,b in ((-9,-2),(2,9)):
            pads.append(box(x+a,x+b,112.35,113.10,seat+8,seat+12))
    return pads


def motor_side_locators():
    # Keep the inboard locating datum. Take up the extra 0.10 mm outboard.
    pads=[]
    for x,seat in ((58,7.5),(196,7.3)):
        for sign in (-1,1):
            inboard=(x<127 and sign==1) or (x>127 and sign==-1)
            inner=9.30 if inboard else 9.40
            lo,hi=sorted((x+sign*inner,x+sign*12.5))
            pads.append(box(lo,hi,119.6,144.8,seat,seat+7.5))
            # Retain the printable 1.2 mm outer wall where the tie crosses the stop.
            lo,hi=sorted((x+sign*12.4,x+sign*(FRONT_TIE_INNER+MOTOR_TIE_SLOT_THICKNESS+1.2)))
            pads.append(box(lo,hi,MOTOR_FRONT_TIE_Y-2.7,MOTOR_FRONT_TIE_Y+2.7,0,seat+7.5))
    return pads


MOTOR_TIE_SLOT_WIDTH = 3.0
MOTOR_TIE_SLOT_THICKNESS = 2.0
# With the inboard flats aligned, the full gearbox/can width difference
# becomes a shoulder on the wheel side. Dimensions taken across the STEP flats.
MOTOR_CAN_HALF_WIDTH = 17.26/2
MOTOR_CAN_INBOARD_SHIFT = 18.60/2 - MOTOR_CAN_HALF_WIDTH
REAR_TIE_LEG_OFFSET = MOTOR_CAN_HALF_WIDTH + MOTOR_TIE_SLOT_THICKNESS/2
GEARBOX_REAR_Y = 149.80
MOTOR_FRONT_TIE_Y = (113.10 + GEARBOX_REAR_Y) / 2
# Distance to the motor-facing edge of the original 1 mm gearbox tie passage.
FRONT_TIE_INNER = 10.20
FRONT_TIE_LEG_OFFSET = FRONT_TIE_INNER + MOTOR_TIE_SLOT_THICKNESS/2
MOTOR_REAR_TIE_Y = GEARBOX_REAR_Y + MOTOR_TIE_SLOT_WIDTH/2
# FIT0450 STEP can radius, adjusted by the gearbox width-to-pocket ratio.
MOTOR_CRADLE_RADIUS = 11.30 * 18.70 / 18.60

def motor_tie_cuts(x,y,leg_offset,top_z,bevel=1.45):
    # The rear passage meets the bottom return at a right angle.
    front=y-MOTOR_TIE_SLOT_WIDTH/2
    half=MOTOR_TIE_SLOT_THICKNESS/2
    inner,outer=leg_offset-half,leg_offset+half
    depth=MOTOR_TIE_SLOT_THICKNESS
    cuts=[]
    for sign in (-1,1):
        section=[(inner-bevel,-.1),(outer,-.1),(outer,top_z),(inner,top_z)]
        if bevel:
            section.extend(((inner,depth+bevel),(inner-bevel,depth)))
        cuts.append(prism([(x+sign*u,front,z) for u,z in section],(0,MOTOR_TIE_SLOT_WIDTH,0)))
    cuts.append(box(x-outer,x+outer,front,front+MOTOR_TIE_SLOT_WIDTH,-.1,depth))
    return cuts


def shape_motor_stops(tub):
    for x,seat,outward in ((58,7.5,-1),(196,7.3,1)):
        # The drive axle crosses the outer wall at Y124. Open the relief through
        # the end of that wall to avoid leaving a thin tooth at its front edge.
        a,b=sorted((x+outward*9.35,x+outward*12.55))
        wheel_slot=box(a,b,119.55,127.5,seat+3,seat+10)
        # Replace both inherited rear posts with one low, round-bottomed seat.
        # The FIT0450 can section has radius 11.30 about the longitudinal axis.
        # Keep the front bearing plane and the continuous rear bridge.
        a,b=sorted((x+outward*13.30,x-outward*14.90))
        rear=box(a,b,149.85,157.45,0,seat+4.5)
        radius=MOTOR_CRADLE_RADIUS
        can_x=x-outward*MOTOR_CAN_INBOARD_SHIFT
        can=cq.Solid.makeCylinder(radius,8,V(can_x,149.7,seat+radius),V(0,1,0))
        transition=box(x-11.5,x+11.5,149.5,149.85,3,seat)
        old_posts=box(x-11.51,x+11.51,149.85,152.51,3,seat+12.1)
        # The donor chassis also contains the lower part of the old short side stops.
        short_stops=box(x-12.51,x+12.51,144.95,149.51,seat,seat+9.1)
        old_tie=box(x-12.5,x+12.5,139.8,144.2,0,seat)
        # Refill the donor opening before cutting the same throat at both stations.
        front_blank=box(x-12.5,x+12.5,114.8,119.2,0,seat)
        tub=tub.cut(wheel_slot,old_posts,short_stops).fuse(old_tie,transition,rear.cut(can),front_blank)
        tub=tub.cut(*motor_tie_cuts(x,MOTOR_FRONT_TIE_Y,FRONT_TIE_LEG_OFFSET,seat+12),
                    *motor_tie_cuts(can_x,MOTOR_REAR_TIE_Y,REAR_TIE_LEG_OFFSET,seat+6,bevel=0))
    return tub


def power_floor(tub,style):
    if style == "open":
        return tub
    inserts=[]
    for x,X,y,Y in POWER_BAYS:
        if style == "closed":
            inserts.append(box(x,X,y,Y,0,3))
        elif style == "grid":
            xc,yc = (x+X)/2,(y+Y)/2
            inserts.extend((box(x,X,yc-1.8,yc+1.8,0,3),
                            box(xc-1.8,xc+1.8,y,Y,0,3)))
        else:
            raise ValueError(style)
    return tub.fuse(*inserts).clean()


def chassis(power_style="open"):
    # M11 is the last M12-equivalent internal chassis before the bumper locks were added.
    s = cq.importers.importStep(str(M11/"01_M11_chassis.step")).val()
    # Clear the old nose skirt right up to both bevel cuts, including its corner stubs.
    s = s.cut(box(53.1,200.9,40.5,51.4,3,55))
    s = s.cut(box(110.8,143.2,295.8,302.2,3,52))
    bevel=panel(0,3,10).cut(panel(-3,2.9,11)).intersect(box(9,53.1,40.5,88.1,3,10))
    s=s.cut(bevel,mirror(bevel))
    for front,y,Y in ((True,154,172),(False,266,283)):
        trim=box(51,72,y,Y,42,58)
        clip=board_clip(front)
        s=s.cut(trim,mirror(trim)).fuse(clip,mirror(clip))
    # The two M11 socket blocks stand on the unbroken 3 mm deck.
    socket=box(24.99,45.01,256.99,273.01,3,20.01)
    s=s.cut(socket,mirror(socket))
    gusset=box(56.9,65.1,279,291.1,3,29.1)
    s=s.cut(gusset,mirror(gusset))
    battery_floor=box(89.8,164.2,92.2,127.8,0,3)
    for x in (104,150):
        battery_floor=battery_floor.cut(box(x-1.9,x+1.9,82.2,137.8,-1,1.5))
    s=s.fuse(battery_floor)
    # The old 2.4 mm wheel guards and their upper lips sit inside the new tub walls.
    # Trim them to deck height before adding the continuous outer shell.
    wheel_guard = box(10.9,15.3,88,195,3,49.1)
    s = s.cut(wheel_guard,mirror(wheel_guard))
    # Clear the inherited recessed posts and both sets of diagonal back braces.
    for trim in (box(10.8,19.4,204.6,305.2,3,95),box(16,108.2,296.3,305.2,3,95)):
        s = s.cut(trim,mirror(trim))
    # Close the M10 front weight-relief windows and optional harness tie pairs.
    for x,X in ((62.5,109.2),(144.8,189.5)):
        s = s.fuse(box(x,X,55.8,76.7,0,3))
    for x in (94,160):
        s = s.fuse(box(x-11.5,x+11.5,141.5,161,0,3))
    # Restore both converter strap tracks to deck thickness up to each flexure slot.
    for y in (200,220):
        for x,X in ((84.5,88.9),(93.2,160.8),(164.9,171.5)):
            s = s.fuse(box(x,X,y-2.2,y+2.2,0,3))
    # Close the remaining optional harness eyelets at the PCB and power stations.
    for x,y in ((84,157),(92,157),(160,161),(168,161),
                (73,225),(81,225),(173,225),(181,225)):
        s = s.fuse(box(x-1.2,x+1.2,y-2.5,y+2.5,0,3))
    # Close narrow pockets left at the ends of floor openings by the new stringers.
    # Keep the main central openings, battery strap channels and converter spring travel.
    for x,X in ((95.5,100.2),(153.8,158.5)):
        for y,Y in ((193.5,197),(203,217),(223,226.5)):
            s = s.fuse(box(x,X,y,Y,0,3))
    for x,X,y in ((89.8,100,92.2),(154,164.2,92.2),
                  (108,109.2,98.2),(144.8,146,98.2)):
        s = s.fuse(box(x,X,y,127.8,0,3))
    # A single straight-sided opening and edge rib replace the two separate
    # floor pockets and their disconnected rib segments on each side.
    for x in (74,176):
        s = s.cut(box(x,x+3,163,228,3,7))
    for reflect in (lambda shape:shape,mirror):
        s = s.fuse(reflect(box(33.9,79.1,186.9,251.1,0,3)))
        bay = box(24.5,69.5,181.5,252,-1,3.1)
        bay = bay.fillet(2,[e for e in bay.Edges() if abs(e.tangentAt().z)>.99])
        s = s.cut(reflect(bay))
    # Restore a flat local floor around the new aperture and remove old caster pin ears.
    s = s.cut(box(89,165,236.65,285.45,2.99,10))
    s = s.fuse(box(89,165,236.65,285.45,0,3))
    opening = box(100,154,240.4,279.6,-1,5)
    opening = opening.fillet(1.4,[e for e in opening.Edges() if abs(e.tangentAt().z)>.99])
    holes=[box(96.6-2.50,96.6+2.50,255.3,264.7,-1,5),
           box(157.4-2.85,157.4+2.85,255.3,264.7,-1,5)]
    # Close the former lid-leg holes and restore the front landing surfaces.
    for x in (68,186):
        s = s.cut(box(x-7.1,x+7.1,61.9,76.1,3,7.1)).fuse(box(x-4,x+4,65.8,72.2,0,3))
    # The inset M11 nose has a 0.25 mm print gap under parts of the skirt.
    # Tie the bottom perimeter directly into the bed-facing surface.
    rim = panel(0,0,1).cut(panel(-2.4,-1,2))
    rear_pad=box(111,143,296+REAR_BOARD_OFFSET[1],302+REAR_BOARD_OFFSET[1],0,4)
    cradle=uwb_cradle()
    tub = s.cut(opening,*holes,*tie_slots()).fuse(rim,tub_wall(),deck_ribs(),rear_pad,cradle,mirror(cradle),*sensor_cradles(),*motor_stop_blocks(),*motor_side_locators(),*motor_front_fit_pads())
    channels = tag_locations(box(-43.875,43.875,-4.7,-1.20,3.15,100))
    windows = [box(x,X,y,Y,-1,4.46) for x,X,y,Y in POWER_BAYS]
    return power_floor(shape_motor_stops(tub).cut(*channels,*windows).clean(),power_style)


def cover():
    # The two ventilation slots are also the lid handholds.
    top = SEAT+1.68
    flat = panel(-.80,SEAT,top)
    slot = box(82.5,102.5,182,260,SEAT-1,top+1)
    slot = slot.fillet(3,[e for e in slot.Edges() if abs(e.tangentAt().z)>.99])
    flat = flat.cut(slot,mirror(slot))
    cap = box(-41.7,41.7,-5.7,0,91.05,top).fuse(
        box(-41.7,41.7,-1.2,0,88.65,top))
    flat = flat.fuse(*tag_locations(cap))
    # End the hanging Tag lips just before the two square posts.
    relief=box(9.25,9.55+CORNER_WIDTH+.30,306.45-CORNER_WIDTH-.30,306.75,88,SEAT)
    return flat.cut(relief,mirror(relief)).fuse(*lid_guides()).clean()


PIN_DIAMETER=3.80
PIN_OFFSET=HALF_PITCH-.30
X_PINS=(127-PIN_OFFSET,127+PIN_OFFSET)
FLANGE=1.0
POCKET_CLEARANCE=.80
PILOT_TOP=9.15
TIE_X=17.53
TIE_WIDTH=2.5
TIE_THICKNESS=1.0
TIE_STOP_X=TIE_X+TIE_WIDTH/2+.17
PIN_TIP_Z=Z_SEAT-FLANGE-4.0

def flange_locators():
    posts=[]
    for x in X_PINS:
        radius=PIN_DIAMETER/2
        post=cylinder(radius,PIN_TIP_Z+.45,Z_SEAT+.05,x,260).fuse(
            cq.Solid.makeCone(radius-.35,radius,.45,V(x,260,PIN_TIP_Z),V(0,0,1)))
        # The circular land locates the steel hole. Below the ear the inboard
        # flat forms a positive lateral stop across the full strap thickness.
        relief=box(127,127+TIE_STOP_X,257,263,PIN_TIP_Z-.05,Z_SEAT-FLANGE+.02)
        posts.append(post.cut(relief if x>127 else mirror(relief)))
    return posts

def ear_tie_loop(width):
    """Illustrative tightened 2.5 mm tie, across the underside of the right ear."""
    x=127+TIE_X
    def rounded(y,lo,hi,r):
        body=box(x-width/2,x+width/2,260-y,260+y,lo,hi)
        return body.fillet(r,[e for e in body.Edges() if abs(e.tangentAt().x)>.99])
    bottom=Z_SEAT-FLANGE
    return rounded(10.65,bottom-TIE_THICKNESS,PILOT_TOP+TIE_THICKNESS,2.2).cut(
        rounded(9.65,bottom,PILOT_TOP,1.2))

def ear_tie_reference():
    x=127+TIE_X
    head=box(x-2.4,x+2.4,250.15,254.85,PILOT_TOP+.03,PILOT_TOP+3.65)
    return ear_tie_loop(TIE_WIDTH).fuse(head).clean()

def ear_tie_passage():
    # A bottom-entry channel lets the strap lie against the steel. Only its
    # two ends pass through the saddle, leaving a solid load-bearing bridge.
    x=127+TIE_X
    lo,hi=x-1.70,x+1.70
    channel=box(lo,hi,248.9,271.1,-3.1,Z_SEAT)
    slots=[box(lo,hi,260+y-1.12,260+y+1.12,-3.1,PILOT_TOP+.1) for y in (-10.1,10.1)]
    return channel.fuse(*slots,ear_tie_loop(3.4)).clean()

def ball_cup_recess():
    return flange_outline(POCKET_CLEARANCE, ear_offset=PIN_OFFSET).extrude(Z_SEAT+3.1).val().translate((127,260,-3.1))


def caster():
    # The top of the continuous flange bears on the underside of the chassis at Z0.
    flange=box(86.4,167.6,234.4,285.6,-3,0)
    flange=flange.fillet(2,[e for e in flange.Edges() if abs(e.tangentAt().z)>.99])
    # Above the flange only the pilot enters the existing rounded chassis aperture.
    pilot=box(100.65,153.35,240.65,279.35,0,9.15)
    pilot=pilot.fillet(1.4,[e for e in pilot.Edges() if abs(e.tangentAt().z)>.99])
    pilot=pilot.chamfer(.45,None,[e for e in pilot.Edges() if e.BoundingBox().zmin>9.14])
    # A ramp at each end of the locating pin prints without support on the upright saddle.
    peg = prism([(94.4,255.6,0),(94.4,264.4,0),(94.4,260.8,3.6),
                 (94.4,259.2,3.6)],(4.4,0,0))
    part=flange.fuse(pilot,peg,mirror(peg)).cut(ball_cup_recess(),*tie_slots())
    passage=ear_tie_passage()
    part=part.cut(passage,mirror(passage))
    return part.fuse(*flange_locators()).clean()


def save(s,name,angle=0):
    assert len(s.Solids())==1 and s.isValid(), name
    cq.exporters.export(s,str(P/(name+".step")))
    oriented = s.rotate((0,0,0),(1,0,0),angle) if angle else s
    vs,fs = oriented.tessellate(.022,.1)
    m=trimesh.Trimesh([p.toTuple() for p in vs],fs)
    m.apply_translation(-m.bounds[0])
    path=P/(name+".stl")
    m.export(path)
    test=trimesh.load_mesh(path)
    assert test.is_volume and test.is_watertight and len(test.split())==1, name


if __name__ == "__main__":
    parts = [(chassis(),"01_M13_tub",0,(.20,.43,.48)),(cover(),"02_M13_flat_lid",180,(.80,.85,.79)),
             (caster(),"03_M13_caster_saddle",180,(.93,.58,.20))]
    coupon_window=box(43.5,72.1,108.5,157.8,-.1,21).fuse(box(72,72.9,149.85,157.45,-.1,21))
    coupon=parts[0][0].intersect(coupon_window).clean()
    save(coupon,"04_M13_motor_fit_36p75x18p70_tie3")
    asm = cq.Assembly(name="M13_vehicle")
    for s,name,rot,rgb in parts:
        print("Exporting",name,flush=True)
        save(s,name,rot)
        asm.add(s,name=name,color=cq.Color(*rgb))
    for side,place in (("left",lambda s:s),("right",mirror)):
        for label,half_width,z,top,color in (("carrier",16,30,70,(.19,.42,.30)),
                                              ("antenna",8,70,80.5,(.78,.59,.25))):
            outline=box(UWB_BOARD_X,UWB_BOARD_X+1.6,UWB_BOARD_Y-half_width,UWB_BOARD_Y+half_width,z,top)
            asm.add(place(outline),name=f"UWB_{label}_envelope_{side}",color=cq.Color(*color))
    from fit0007_reference import fit0007
    asm.add(fit0007().translate((127,260,Z_SEAT)),name="FIT0007_photo_reference",color=cq.Color(.68,.71,.74))
    tie=ear_tie_reference()
    for name,body in (("left",mirror(tie)),("right",tie)):
        asm.add(body,name=f"ear_cable_tie_{name}_reference",color=cq.Color(.16,.53,.33))
    asm.save(str(P/"M13_assembly.step"))
    (P/"card_bounds.json").write_text(json.dumps(card_bounds(),indent=2))
