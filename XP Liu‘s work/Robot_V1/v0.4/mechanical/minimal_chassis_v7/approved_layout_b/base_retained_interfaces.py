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
for x in [-101,46]:rect(base,'Phone elastic front return',x,-103,55,2.8,0,3,'cut')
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
