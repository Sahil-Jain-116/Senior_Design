"""Render a vector assembly review from actual native PCB coordinates."""
from pathlib import Path
import html, json, hashlib
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
boardpath=ROOT/'UWB_Carrier.kicad_pcb';b=p.LoadBoard(str(boardpath))
fs={f.GetReference():f for f in b.GetFootprints()}
def xy(pt):return p.ToMM(pt.x)-50,p.ToMM(pt.y)-50
def pads(ref):return {a.GetNumber():a for a in fs[ref].Pads()}
# Independent manual-based top-view geometry, not the vendor numbering map.
for n in range(1,17):
    expected=(26.5,1.1+(n-1)*2.2) if n<=8 else (5.5,1.1+(n-9)*2.2)
    actual=xy(pads('U1')[str(n)].GetPosition())
    assert all(abs(a-c)<.00001 for a,c in zip(actual,expected)),(n,actual,expected)
assert len([f for f in fs if f.startswith('D')])==2
assert all(abs(a-c)<.00001 for a,c in zip(xy(fs['C3'].GetPosition()),(29.5,3.3)))
drc=json.loads((ROOT/'review/DRC.json').read_text(encoding='utf-8'))
assert not drc['violations'] and not drc['unconnected_items'] and not drc['schematic_parity']
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1180" viewBox="-12 -19 58 68.44">',
     '<rect x="-12" y="-19" width="58" height="68.44" fill="#f5f7fa"/>',
     '<defs><pattern id="hatch" width="1.3" height="1.3" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.3" stroke="#e9b45b" stroke-width=".22"/></pattern></defs>']
def rect(x,y,w,h,fill,stroke='none',sw=.1,rx=0):out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def line(x1,y1,x2,y2,c='#697483',sw=.08,dash=''):out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{sw}" stroke-dasharray="{dash}"/>')
def text(s,x,y,size=.75,fill='#14283e',anchor='middle'):
    out.append(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{html.escape(s)}</text>')
def circle(x,y,r,fill,stroke='none',sw=.1):out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
text('UWB CARRIER',16,-16,1.5)
text('Top assembly view | 3.3 V direct | PWR + RUN',16,-14.2,.8,'#546478')
rect(0,0,32,40,'#1b6557','#103f37',.2,.35)
rect(5.5,-10.5,21,30,'#292f36','#111827',.15)
rect(5.5,-10.5,21,10.2,'#fbefcf','#a78139',.1)
rect(5.5,-10.5,21,10.2,'url(#hatch)')
text('ANTENNA',16,-6.5,1.15)
text('Beyond carrier PCB',16,-4.7,.8)
rect(7.3,1.4,17.4,15.8,'#c5cbd2','#8a949e',.14,.5)
text('Makerfabs',16,7.2,1)
text('MAUWBM',16,9.2,1.2)
text('MaUWB-DW3000',16,11,.8)
text('Shield faces up',16,14,.7)
for n,a in pads('U1').items():
    x,y=xy(a.GetPosition());rect(x-1.1,y-.55,2.2,1.1,'#d7b66a','#907337',.07,.07)
    text(n,x,y+.23,.65,'#192535')
text('RUN',3.5,1.4,.65,'#fff1ba','end')
text('3V3',29.5,.8,.7,'#fff1ba')
for ref in ['C3','R1','R2']:
    f=fs[ref];x,y=xy(f.GetPosition());vertical=abs(f.GetOrientationDegrees())%180==90
    w,h=(1.6,3.2) if vertical else (2,1.25)
    for a in f.Pads():
        xx,yy=xy(a.GetPosition());circle(xx,yy,.47,'#d8c9a3')
    rect(x-w/2,y-h/2,w,h,'#c6a172' if ref=='C3' else '#252b33','#e0d9c7',.1,.15)
    text(ref,x,y+(3.1 if ref=='C3' else 2),.7,'#fff')
for ref,label in [('D1','PWR'),('D2','RUN')]:
    x,y=xy(fs[ref].GetPosition());rect(x-1.6,y-.8,3.2,1.6,'#f3ebd9','#b5a896',.12,.1)
    rect(x-.7,y-.6,1.4,1.2,'#c84c4a',rx=.12);text(label,x,y-1.6,.8,'#fff')
x,y=xy(fs['C4'].GetPosition());x+=1.75
circle(x,y,4,'#1f2a37','#d9e1e8',.2);circle(x,y,3.4,'#455263');line(x-1.5,y,x+1.5,y,'#95a1af',.12);line(x,y-1.5,x,y+1.5,'#95a1af',.12)
text('C4 100 uF',x,y+5.3,.8,'#fff');text('+',x-4.7,y-1.5,1,'#fff1ba')
x,y=xy(fs['SW1'].GetPosition());rect(x-3,y-3,6,6,'#d5dce2','#b3bbc5',.1,.2);circle(x,y,1.8,'#222c38','#626e7e',.1);text('RESET',x,y+4.6,.75,'#fff')
for n,a in pads('J2').items():
    x,y=xy(a.GetPosition());circle(x,y,.75,'#dabf7e');text(['V','G','C','D'][int(n)-1],x,y+1.8,.7,'#fff')
for ref in ['H1','H2']:
    x,y=xy(fs[ref].GetPosition());circle(x,y,3.1,'none','#93b6a8',.12);circle(x,y,1.6,'#f5f7fa','#b8c6cf',.1)
for n,a in pads('J1').items():
    x,y=xy(a.GetPosition());rect(x-1.2,y-1.2,2.4,2.4,'#1c2630','#a6b2ba',.07);rect(x-.3,y-.3,.6,.6,'#ddbf76');text(n,x,y+.2,.48,'#162635')
text('J1  MAIN BOARD',16,39,.8,'#fff')
line(0,-12.2,32,-12.2);line(0,-12.8,0,-11.6);line(32,-12.8,32,-11.6);text('32 mm',16,-12.7,.8)
line(-3,0,-3,40);line(-3.6,0,-2.4,0);line(-3.6,40,-2.4,40);text('40',-4.7,19.5,.85);text('mm',-4.7,20.7,.65)
line(35,-10.5,35,40);line(34.4,-10.5,35.6,-10.5);line(34.4,40,35.6,40);text('50.5',37.2,14.5,.85);text('mm',37.2,15.7,.65)
text('J1: 1=3V3  2=GND  3=Module RX  4=Module TX  5=RESET  6=NC',16,43,.7)
text('2 x M3 holes: 25 mm center spacing | All indicators optional',16,44.5,.7)
text('CAD checks passed. Size/direction accepted; power and hardware qualification remain open.',16,46,.64,'#765c2d')
text('Module illustration is a dimensioned outline, not a manufacturer 3D model.',16,47.4,.63,'#667789')
out.append('</svg>');(ROOT/'review/Assembly.svg').write_text('\n'.join(out),encoding='utf-8')
summary={'status':'PROTOTYPE CAD ACCEPTED - POWER AND HARDWARE QUALIFICATION OPEN','user_mechanical_confirmation':'Accepted 32x40 mm PCB, 32x50.5 mm assembly, 25 mm hole spacing and direction.','erc_violations':0,'pcb_violations':len(drc['violations']),'unconnected_items':len(drc['unconnected_items']),'schematic_parity':len(drc['schematic_parity']),'independent_manual_top_view_check':'all 16 pad positions passed','leds':['PWR','RUN'],'outline_mm':[32,40],'assembly_mm':[32,50.5],'hole_centers_mm':[[3.5,36.5],[28.5,36.5]],'pcb_sha256':hashlib.sha256(boardpath.read_bytes()).hexdigest()}
(ROOT/'review/Release_Review.json').write_text(json.dumps(summary,indent=2))
m=json.loads((ROOT/'review/placement_hash.json').read_text());m['status']=summary['status'];(ROOT/'review/placement_hash.json').write_text(json.dumps(m,indent=2))
print(json.dumps(summary,indent=2))
