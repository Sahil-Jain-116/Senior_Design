"""Audit support extrusion against the ball insertion opening and the cable-tie passages."""
from pathlib import Path
import re
import sys
import zipfile
from math import atan2,ceil,cos,hypot,pi,sin,sqrt
from shapely.geometry import Point,LineString,box
from shapely.ops import unary_union
from build_vehicle import PILOT_TOP,TIE_X,POCKET_CLEARANCE,X_PINS
from fit0007_reference import RIM_RADIUS,EAR_RADIUS

def audit(path):
    with zipfile.ZipFile(path) as archive:
        lines=archive.read("Metadata/plate_1.gcode").decode(errors="replace").splitlines()
    aperture=unary_union([Point(127,260).buffer(RIM_RADIUS+POCKET_CLEARANCE,64)]+
                         [Point(x,260).buffer(EAR_RADIUS+POCKET_CLEARANCE,64) for x in X_PINS]).convex_hull
    slots=[box(x-1.25,y-.5,x+1.25,y+.5) for x in (127-TIE_X,127+TIE_X)
           for y in (249.9,270.1)]
    paths=[box(x-1.25,249.4,x+1.25,270.6) for x in (127-TIE_X,127+TIE_X)]
    areas=[('flange',aperture,-3,6.15),('tie_entries',unary_union(slots),-3,PILOT_TOP),
           ('tie_channels',unary_union(paths),-3,5.15)]
    hits={name:0 for name,*_ in areas}
    feature='';height=0.;layer=.16;width=.6;last=(0,0);support=0
    for line in lines:
        if line.startswith('; FEATURE:'):feature=line.split(':')[1].strip()
        if line.startswith('; Z_HEIGHT:'):height=float(line.split(':')[1])
        if line.startswith('; LAYER_HEIGHT:'):layer=float(line.split(':')[1])
        if line.startswith('; LINE_WIDTH:'):width=float(line.split(':')[1])
        if not line.startswith(('G1 ','G0 ','G2 ','G3 ')):continue
        d={a:float(b) for a,b in re.findall(r'([XYEIJP])(-?[\d.]+)',line.split(';')[0])}
        xy=(d.get('X',last[0]),d.get('Y',last[1]));prev=last;last=xy
        if 'support' not in feature.lower() or d.get('E',0)<=0:continue
        points=[prev,xy]
        if line.startswith(('G2 ','G3 ')):
            cx,cy=prev[0]+d['I'],prev[1]+d['J']
            radius=hypot(d['I'],d['J'])
            start=atan2(prev[1]-cy,prev[0]-cx)
            end=atan2(xy[1]-cy,xy[0]-cx)
            direction=-1 if line.startswith('G2 ') else 1
            sweep=(direction*(end-start))%(2*pi) or 2*pi
            # Chords under 0.4 mm, with at most 5 degrees between samples.
            count=max(1,ceil(sweep*max(radius/.4,36/pi)))
            points=[prev]+[(cx+radius*cos(start+direction*sweep*i/count),
                            cy+radius*sin(start+direction*sweep*i/count))
                           for i in range(1,count)]+[xy]
        elif xy==prev:continue
        support+=1
        segment=LineString([(x-38,420-y) for x,y in points])
        z=PILOT_TOP-height
        for name,shape,lo,hi in areas:
            if z<=hi and z+layer>=lo and segment.distance(shape)<=max(.3,width/2)+.01:
                hits[name]+=1
    print('Support extrusions:',support,'in protected areas:',hits)
    assert support and not any(hits.values()),hits
if __name__=='__main__':
    audit(Path(sys.argv[1]))
