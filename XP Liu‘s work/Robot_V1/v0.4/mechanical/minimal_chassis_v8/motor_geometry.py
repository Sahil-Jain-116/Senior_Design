"""Integral motor saddles: rigid outboard capture and accessible inboard snaps.

Coordinates match the official motor references retained in M07B. The gearbox
is 18.6 mm across the two flats and 22.5 mm from its bearing face to its roof.
Nominal fit remains subject to a physical PLA insertion/retention trial.
"""
def motor_rect(co,name,x,y,w,h,z,t):
    return rect(co,name,x-127,y-145,w,h,z,t)

def build_motor_mount(co,side):
    cx=127+side*60
    seat=7.3 if side>0 else 7.5
    roof=seat+22.5
    # Canonical motor-right section; mirror about the motor centre for left.
    def mx(a):return cx-side*a
    def boxx(a,b):return sorted([mx(a),mx(b)])
    def block(name,a,b,y,h,z,t):
        lo,hi=boxx(a,b)
        return motor_rect(co,'M08 motor '+name+' '+str(side),lo,y,hi-lo,h,z,t)
    def section(name,pts,cy,width):
        profile_xz(co,'M08 motor '+name+' '+str(side),[(mx(x)-127,z) for x,z in pts],cy-145,width)
    block('direct broad bearing seat',-12.5,12.5,113,36.5,3,seat-3)
    # End stops act on gearbox shoulders, leaving the front boss and rear can open.
    for a,b in [(-9,-5),(5,9)]:block('front shoulder stop',a,b,110.8,1.8,3,seat+6-3)
    for a,b in [(-11.5,-8.7),(8.7,11.5)]:block('rear shoulder stop',a,b,150,2.5,3,seat+6-3)
    # Low side datums carry shear without stiffening the free spring fingers.
    for a,b in [(-11.5,-9.5),(9.5,11.5)]:
        block('gearbox side datum',a,b,128.5,3,seat,4)
        block('gearbox rear datum',a,b,146.5,3,seat,4)
    for cy in [117,142]:
        # Outer side: fixed bearing wall and 0.8 mm top capture.
        fixed=[(-12.5,3),(-9.5,3),(-9.5,roof+.2),(-8.5,roof+.2),
               (-8.5,roof+1.2),(-10.3,roof+3),(-12.5,roof+3)]
        section('fixed outboard hook',fixed,cy,6)
        # Inner side: 1.8 mm flexible wall, 0.8 mm overlap, 45-degree lead-in.
        spring=[(9.5,3),(12.5,3),(12.5,6),(11.3,8),(11.3,roof+3),
                (10.3,roof+3),(8.5,roof+1.2),(8.5,roof+.2),(9.5,roof+.2)]
        section('accessible inboard snap',spring,cy,6)
    return {'side':side,'center_x_mm':cx,'seat_z_mm':seat,'gearbox_top_z_mm':roof,
            'side_gap_mm':19.0,'side_clearance_mm':.2,'capture_overlap_mm':.8,
            'seat_to_lip_gap_mm':22.7,'spring_wall_mm':1.8,'snap_width_mm':6,
            'snap_centres_y_mm':[117,142],'installation':'Hook outer edge, then press inner edge down',
            'release':'Spread the two inboard snaps toward chassis centre, then lift inner motor edge',
            'status':'Unvalidated physical PLA fit; independent fit coupons supplied'}
