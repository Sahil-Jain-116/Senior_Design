"""Draw the requested three-unit breakaway concept; not a manufacturing panel."""
from pathlib import Path
import html
R=Path(__file__).resolve().parents[1]/'review'
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="780" viewBox="-8 -11 116 64.63">', '<rect x="-8" y="-11" width="116" height="64.63" fill="#f5f7fa"/>']
def rect(x,y,w,h,fill,stroke='none',sw=.15):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def line(x1,y1,x2,y2,c='#718093',sw=.12,dash=''):s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{sw}" stroke-dasharray="{dash}"/>')
def text(t,x,y,size=1,fill='#1a2f46'):s.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-family="Arial,sans-serif" font-size="{size}" fill="{fill}">{html.escape(t)}</text>')
def circle(x,y,r,fill,stroke='none'):s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width=".1"/>')
text('THREE IDENTICAL UWB CARRIERS / BREAKAWAY PROPOSAL',50,-7.5,1.8)
text('Mouse-bite tabs | 2 mm routed gaps | Not manufacturing data',50,-5,1.15,'#5b6e7e')
for i,x in enumerate([0,34,68],1):
    rect(x,0,32,40,'#216b5a','#114536',.2)
    rect(x+5.5,1.1,21,18.4,'#c5ccd3','#243447')
    text('MAUWBM',x+16,8,1.5);text('TOP VIEW',x+16,10,1)
    text('UWB '+str(i),x+16,23,1.5,'#fff')
    text('32 x 40 mm',x+16,25.5,1.2,'#fff')
    text('Antenna faces this edge',x+16,3,1,'#384f60')
    for hx in [3.5,28.5]:circle(x+hx,36.5,1.6,'#f5f7fa')
    for j in range(6):rect(x+9.65+j*2.54-1.1,34.9,2.2,2.2,'#253440','#dfc486',.08)
for x in [32,66]:
    for y in [7,20]:
        rect(x,y,2,5,'#d4ac60','#8b682d',.1)
        for xx in [x,x+2]:
            for j in range(6):circle(xx,y+.5+.8*j,.3,'#f5f7fa','#8b682d')
    text('2 mm',x+1,29,1,'#526476')
    line(x+1,31,x+1,39,'#9a7534',.12,'.6 .6')
line(0,-1.8,100,-1.8);line(0,-2.5,0,-1);line(100,-2.5,100,-1);text('100 mm',50,-2.4,1.2)
line(-3,0,-3,40);line(-3.7,0,-2.3,0);line(-3.7,40,-2.3,40);text('40',-5,19,1.2);text('mm',-5,21,1)
text('5 panels x 3 copies = 15 carriers; populate the 6 needed for this project.',50,44,1.2)
text('Separate bare boards before soldering. Smooth tab remnants as needed.',50,46.5,1.1)
text('Concept only: tab positions, copper clearances, course approval and quotation still pending.',50,49,1,'#846325')
s.append('</svg>');(R/'Panel_3up_Proposal.svg').write_text('\n'.join(s),encoding='utf-8')
print('Saved 100 x 40 mm three-up mouse-bite proposal; no panel Gerbers generated.')
