base=comp('01_BASE_B_centered_PCB_sloped_front_supports')

rect(base,'Final flat deck',-112,-137,'deck_width','deck_length',0,'floor_t')

for side in [-1,1]:rect(base,'Open D65 wheel relief',72 if side>0 else -112,-56.5,40,71,0,3,'cut')

for s in [-1, 1]:
    cx = s * 60
    dx = -s * 26
    dy = 52
    seat = 7.3 if s > 0 else 7.5
    px = s * 48.25
    x0 = (60 if s > 0 else -73.7) + dx
    for yy in [-75, -55.7]:
        rect(base, 'Motor dock bearing cheek', x0, yy + dy, 13.7, 2.7, 3, 9)
    rect(base, 'Motor dock inside stop', (58 if s > 0 else -60) + dx, -75 + dy, 2, 22, 3, 9)
    hole_y(base, 'Motor tray optional cross pin', s * 42, -64 + dy, 6, 'pin_bore', 26)
    for xx in [cx - 12.6, cx + 9.6]:
        rect(base, 'Motor cover direct bearing cheek', xx, -67 + dy, 3, 12, 3, seat + 3)
    for xx in [cx - 13, cx + 10.8]:
        rect(base, 'Motor cover leg pocket', xx, -65.3 + dy, 2.2, 8.6, 8.5, 8, 'cut')
    rect(base, 'Inboard rigid cover boss pocket', px - 2.2, -65.3 + dy, 4.4, 8.6, 9, 7, 'cut')
    hole_y(base, 'Motor cap retaining cross bore', px, -61 + dy, 11.5, 'pin_bore', 20)
    for yy in [-67.45, -54.55]:
        hole_y(base, 'Motor pin head clearance', px, yy + dy, 11.5, 3.4, 1.1)

for s in [-1, 1]:
    x = s * 72 - 14
    lo = 56 if s > 0 else -88
    rect(base, 'Phone rear sliding keyway', 46 if s > 0 else -101, -77, 55, 3.6, 0, 3, 'cut')
    for yy, depth in [(-101.7, 5.7), (-72.7, 3.7)]:
        rect(base, 'Phone adjustable pin rail', lo, yy, 32, depth, 3, 4)
    for off in [-10, -5, 0, 5, 10]:
        hole_y(base, 'Phone width index', s * 72 + off, -85.35, 5, 'pin_bore', 36)

for s in [-1, 1]:

    def span(a, b):
        return (a, b) if s > 0 else (-b, -a)
    for yy in [-85, 151]:
        a, b = span(104, 116)
        rect(base, 'Broad integral shell bearing ear', a, yy - 9, b - a, 18, 0, 3)
        a, b = span(103.7, 116.3)
        a, b = span(104.3, 108)
        rect(base, 'Shell pin bearing cheek', a, yy - 5, b - a, 10, 3, 21)
        a, b = span(110.5, 113)
        a, b = span(108.3, 110.8)
        for co in [base]:
            hx(co, 'Shell transverse filament pin', s * 107.55, yy, 15, 'pin_bore', 10)

for sign in [-1, 1]:
    profiles = []
    for x, y, z in [(sign * 84, 30, 3), (sign * 66, 18, 48)]:
        sk = base.sketches.add(plane(base, z))
        sk.name = 'FINAL front strut section'
        ls = sk.sketchCurves.sketchLines.addTwoPointRectangle(p(x + 123, y + 141), p(x + 131, y + 149))
        for ln in ls:
            ln.isFixed = True
        profiles.append(sk.profiles.item(0))
        sk.isVisible = False
    inp = base.features.loftFeatures.createInput(f.FeatureOperations.JoinFeatureOperation)
    for profile in profiles:
        inp.loftSections.add(profile)
    inp.isSolid = True
    base.features.loftFeatures.add(inp).name = 'FINAL front sloped PCB support'
    x = sign * 66
    rect(base, 'FINAL front PCB head', x - 4, 14, 8, 8, 48, 4)
    y = 130
    rect(base, 'FINAL rear straight PCB column', x - 4, y - 4, 8, 8, 3, 'pcb_bottom-floor_t')
    pi = base.constructionPlanes.createInput()
    pi.setByOffset(base.yZConstructionPlane, val(x - 4 + 127))
    pl = base.constructionPlanes.add(pi)
    pl.isLightBulbOn = False
    sk = base.sketches.add(pl)
    sk.name = 'FINAL rear PCB triangular floor gusset'
    pts = [sk.modelToSketchSpace(p(x - 4 + 127, 279, 3)), sk.modelToSketchSpace(p(x - 4 + 127, 291, 3)), sk.modelToSketchSpace(p(x - 4 + 127, 279, 29))]
    for i in range(3):
        sk.sketchCurves.sketchLines.addByTwoPoints(pts[i], pts[(i + 1) % 3]).isFixed = True
    inp = base.features.extrudeFeatures.createInput(sk.profiles.item(0), f.FeatureOperations.JoinFeatureOperation)
    inp.setDistanceExtent(False, val(8))
    base.features.extrudeFeatures.add(inp).name = 'FINAL rear PCB triangular rib'
    sk.isVisible = False
    x = sign * 92
    rect(base, 'FINAL UWB socket shoulder', x - 10, 112, 20, 16, 3, 17)
    rect(base, 'FINAL UWB mortise', x - 6.3, 116.7, 12.6, 6.6, 3, 18, 'cut')
    hole_y(base, 'FINAL UWB transverse pin', x, 120, 12, 'pin_bore', 20)

progress('Final centered PCB supports and UWB sockets built')

dy = -20

rect(base, 'Caster ball opening B', -19, 116 + dy, 38, 38, 0, 3, 'cut')

for x in [-27, 23]:
    rect(base, 'Caster flange access B', x, 118 + dy, 4, 30, 0, 3, 'cut')

for x in [-29, 29]:
    rect(base, 'Caster tongue mortise B', x - 2.3, 112.7 + dy, 4.6, 6.6, 0, 3, 'cut')

for x in [-23, 19]:
    rect(base, 'Caster tie access B', x, 121 + dy, 4, 28, 0, 3, 'cut')

for s in [-1, 1]:
    for a, b in [(22, 25.7), (32.3, 36)]:
        lo, hi = (a, b) if s > 0 else (-b, -a)
        rect(base, 'Caster pin bearing cheek B', lo, 112 + dy, hi - lo, 8, 3, 6)
    hx(base, 'Caster saddle pin B', s * 29, 116 + dy, 6, 'pin_bore', 18)

for x, y, w, gap, bottom, grip, capture_width, label in [(-32.8, -137, 25.8, 1.4, 20, 12, 1.7, 'ToF right'), (32.8, -137, 25.8, 1.4, 20, 12, 1.7, 'ToF left'), (0, -137, 27.3, 1, 12, 8, 4.15, 'Front ESP')]:
    ow = 30.4 if 'ToF' in label else 32
    rect(base, label + ' bottom support B', x - ow / 2, y, ow, 6, 3, bottom - 3)
    wall = (ow - w) / 2
    for sign in [-1, 1]:
        xx = x + w / 2 if sign > 0 else x - ow / 2
        rect(base, label + ' lateral guide B', xx, y, wall, 6, bottom, grip)
        lx = x + w / 2 - capture_width if sign > 0 else x - ow / 2
        ww = wall + capture_width
        front_depth = (6 - gap) / 2
        fw = wall + 0.7 if 'ToF' in label else ww
        fx = x + w / 2 - 0.7 if sign > 0 and 'ToF' in label else lx
        rect(base, label + ' front capture B', fx, y, fw, front_depth, bottom, grip)
        rect(base, label + ' rear capture B', lx, y + front_depth + gap, ww, front_depth, bottom, grip)
    if 'ToF' in label:
        for xx in [x - 11.7, x + 11.2]:
            rect(base, 'ToF header corner relief B', xx, y + 4.4, 0.5, 1.7, 22.4, 9.7, 'cut')

x = 0

y = 151

w = 27.3

ow = 32

wall = (ow - w) / 2

capture_width = 4.15

rect(base, 'FINAL centered rear ESP footing', -16, y, 32, 6, 3, 3)

for sign in [-1, 1]:
    xx = w / 2 if sign > 0 else -ow / 2
    lx = w / 2 - capture_width if sign > 0 else -ow / 2
    rect(base, 'FINAL rear ESP lateral guide', xx, y, wall, 6, 6, 8)
    for yy in [y, y + 3.5]:
        rect(base, 'FINAL rear ESP edge capture', lx, yy, wall + capture_width, 2.5, 6, 8)

x0, x1, y0, y1 = (98.2, 155.8, 61.7, 154.3)

for xx in [x0 - 2.3, x1 + 0.3]:
    for yy in [y0 + 5, y1 - 11]:
        rect(base, 'FINAL centered battery side locator', xx - 127, yy - 145, 2, 6, 3, 2)

for yy in [y0 - 2.3, y1 + 0.3]:
    rect(base, 'FINAL centered battery end locator', -9, yy - 145, 18, 2, 3, 2)

def battery_map(x, y):
    return (127 - (y - 264), 108 + (x - 70.3))

for xx in [-79.7, -33.7]:
    for yy in [91.2, 141.8]:
        coords = [battery_map(x, y) for x in [xx - 1.8 + 127, xx + 1.8 + 127] for y in [yy + 145, yy + 150]]
        rect(base, 'FINAL battery deck tie route', min((q[0] for q in coords)) - 127, min((q[1] for q in coords)) - 145, 5, 3.6, 0, 3, 'cut')

for x, y in [battery_map(28, 238), battery_map(112.6, 290), (93, 188.2), (160, 231.8)]:
    hz(base, 'FINAL power frame pin', x - 127, y - 145, 'pin_bore', 3)
    hz(base, 'FINAL power lower head recess', x - 127, y - 145, 3.4, 0.7)

for label, x0, x1, y0, y1 in [('Converter', 88.8, 168, 186, 234)]:
    for xx in [x0 - 2.3, x1 + 0.3]:
        for yy in [y0 + 5, y1 - 11]:
            rect(base, label + ' outer side locator B', xx - 127, yy - 145, 2, 6, 3, 2)
    for yy in [y0 - 2.3, y1 + 0.3]:
        rect(base, label + ' outer end locator B', (x0 + x1) / 2 - 9 - 127, yy - 145, 18, 2, 3, 2)

for yy in [35, 85]:
    for xx in [-51, -43]:
        rect(base, 'Open wiring tie pair B', xx, yy, 2.5, 6, 0, 3, 'cut')

for s in [-1, 1]:
    rect(base, 'Side Tag rail deck relief B', 106.5 if s > 0 else -112, 58.9, 5.5, 82.2, 0, 3, 'cut')
    rect(base, 'Rear Tag rail deck relief B', 19 if s > 0 else -101, 150.1, 82, 6.9, 0, 3, 'cut')

progress('Final caster, sensors, power locators and Tag reliefs built')

for side in [-1, 1]:

    def xmap(x):
        return x - 127 if side < 0 else 127 - x
    for which, cy, guide_y in [('front', 165, 160), ('rear', 273, 278)]:
        if which == 'front':
            root = [(54, 24), (58, 30), (58, 34), (49.8, 34), (49.8, 30)]
        else:
            root = [(57, 22.8), (59, 22.8), (59, 34), (49.8, 34), (49.8, 30)]
        profile_xz(base, 'PCB SNAP ' + which + ' floor-supported arm root', [(xmap(x), z) for x, z in root], cy - 145, 6)
        arm = [(49.8, 34), (51, 34), (51, 48), (56.7, 53.7), (57.6, 53.7), (57.6, 54.7), (54.1, 58.2), (49.8, 58.2)]
        profile_xz(base, 'PCB SNAP flexible side arm1p2 and45deg lead-in', [(xmap(x), z) for x, z in arm], cy - 145, 6)
        tab = [(49.8, 53.2), (49.8, 57.2), (47.8, 57.2), (47.8, 55.2)]
        profile_xz(base, 'PCB SNAP outward release tab', [(xmap(x), z) for x, z in tab], cy - 145, 6)
        guide = [(57, 46.2), (58, 46.2), (58, 50), (56.7, 50), (56.7, 53.4), (55.2, 53.4), (55.2, 48)]
        profile_xz(base, 'PCB SNAP separate rigid side datum', [(xmap(x), z) for x, z in guide], guide_y - 145, 2)
        x = side * 66
        yy = 157.3 if which == 'front' else 279.3
        anchor = 157.3 if which == 'front' else 278
        rect(base, 'PCB SNAP end datum bearing foot', x - 2, anchor - 145, 4, 3.3, 48.5, 1.5)
        rect(base, 'PCB SNAP front rear locating face', x - 2, yy - 145, 4, 1.4, 50, 3.4)
    progress('Built two side snap clips on ' + ('right' if side < 0 else 'left'))

assert base.bRepBodies.count==1 and base.bRepBodies.item(0).isSolid

progress('Four integrated PCB side snap clips built')
