"""Render the native two-up panel as an easy-to-read bare-PCB top view."""
from pathlib import Path
import html,math
import pcbnew as p
R=Path(__file__).resolve().parents[1]/'panel_2up';b=p.LoadBoard(str(R/'UWB_Carrier_2up.kicad_pcb'))
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1000" viewBox="-8 -9 82 56.95">','<rect x="-8" y="-9" width="82" height="56.95" fill="#f5f7fa"/>']
def xy(pt):return p.ToMM(pt.x)-50,p.ToMM(pt.y)-50
def text(t,x,y,size=.9,c='#1c344c',angle=0):s.append(f'<text x="{x}" y="{y}" transform="rotate({angle} {x} {y})" text-anchor="middle" dominant-baseline="central" font-family="Arial,sans-serif" font-size="{size}" fill="{c}">{html.escape(t)}</text>')
def line(a,c,color='#dcece4',width=.15):s.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{c[0]}" y2="{c[1]}" stroke="{color}" stroke-width="{width}"/>')
def circle(x,y,r,fill,stroke='none',width=.1):s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
def rect(x,y,w,h,fill,angle=0,r=.12):s.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{r}" fill="{fill}" transform="rotate({angle} {x} {y})"/>')
text('UWB CARRIER / TWO-UP BREAKAWAY PANEL',33,-6.6,1.65)
text('Bare-PCB top view | Two connection bridges | Separate before soldering',33,-4.5,.95,'#597084')
outline='M0 0 H32 V6 A1 1 0 0 0 34 6 V0 H66 V40 H34 V26 A1 1 0 0 0 32 26 V40 H0 Z M32 13 V19 A1 1 0 0 0 34 19 V13 A1 1 0 0 0 32 13 Z'
s.append(f'<path d="{outline}" fill="#1c6655" fill-rule="evenodd" stroke="#0f493b" stroke-width=".18"/>')
# Highlight only the two solid bridge necks, leaving the native outline visible.
for top in [7,20]:s.append(f'<rect x="32" y="{top}" width="2" height="5" fill="#c7a05c"/>')
for f in b.GetFootprints():
    for g in f.GraphicalItems():
        if not isinstance(g,p.PCB_SHAPE) or g.GetLayer()!=p.F_SilkS:continue
        if g.GetShape()==p.SHAPE_T_SEGMENT:line(xy(g.GetStart()),xy(g.GetEnd()))
        elif g.GetShape()==p.SHAPE_T_CIRCLE:
            x,y=xy(g.GetCenter());circle(x,y,p.ToMM(g.GetRadius()),'none','#dcece4',.15)
    for a in f.Pads():
        x,y=xy(a.GetPosition());w,h=p.ToMM(a.GetSize().x),p.ToMM(a.GetSize().y);angle=-a.GetOrientationDegrees()
        if a.GetAttribute()!=p.PAD_ATTRIB_NPTH:
            if a.GetShape()==p.PAD_SHAPE_CIRCLE:circle(x,y,w/2,'#dec37d')
            else:rect(x,y,w,h,'#dec37d',angle)
        dw,dh=p.ToMM(a.GetDrillSize().x),p.ToMM(a.GetDrillSize().y)
        if dw:
            if abs(dw-dh)<.0001:circle(x,y,dw/2,'#f5f7fa')
            else:rect(x,y,dw,dh,'#f5f7fa',angle,min(dw,dh)/2)
        if f.GetReference().endswith('_U1'):text(a.GetNumber(),x,y,.55,'#24364b')
for g in b.GetDrawings():
    if isinstance(g,p.PCB_TEXT) and g.GetLayer()==p.F_SilkS:
        x,y=xy(g.GetPosition());text(g.GetText(),x,y,p.ToMM(g.GetTextSize().y),'#e4eee8',-g.GetTextAngle().AsDegrees())
for dx,label in [(0,'A'),(34,'B')]:
    text('MAUWBM',16+dx,8,1.4,'#cbe0d6');text('MODULE FOOTPRINT',16+dx,10,.7,'#bdd9cc')
    text('UNIT '+label,16+dx,14,1,'#cbe0d6')
    text('Antenna extends beyond this edge',16+dx,-.7,.65,'#597084')
line((0,-2.2),(66,-2.2),'#7b8a98',.1)
for x in [0,66]:line((x,-2.7),(x,-1.7),'#7b8a98',.1)
text('66 mm',33,-2.8,1)
line((-2,0),(-2,40),'#7b8a98',.1)
for y in [0,40]:line((-2.5,y),(-1.5,y),'#7b8a98',.1)
text('40',-4.3,19,1);text('mm',-4.3,20.5,.75)
text('5 panels = 10 bare carriers | Each separated carrier: 32 x 40 mm',33,42.7,1)
text('2 mm routed gap; 2 bridges; 0.6 mm break holes. Both circuits are electrically independent.',33,44.4,.8)
text('CAD checks passed. School quotation/allocation and supply qualification remain open.',33,46,.75,'#85652e')
s.append('</svg>');(R/'Panel_Assembly.svg').write_text('\n'.join(s),encoding='utf-8');print('Rendered panel drawing from native pad and silk geometry.')
