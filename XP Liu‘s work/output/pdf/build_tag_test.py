"""Create exact-scale Letter AprilTag sheets from the existing project sources."""
from pathlib import Path
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from pypdf import PdfReader
import json

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SOURCE = ROOT / 'Robot_V1/v0.4/mechanical/vehicle_r10/tag_sources'
PDF = OUT / 'AprilTag_Letter_50mm_80mm_Test.pdf'
c = canvas.Canvas(str(PDF), pagesize=letter, pageCompression=1)
c.setTitle('ECE445 AprilTag test sheets - 50 mm and 80 mm - Letter')
c.setAuthor('ECE445')
c.setViewerPreference('PrintScaling', 'None')
W,H = letter
manifest = []

def text(x,y,s,size=10,bold=False):
    c.setFillColorRGB(0,0,0)
    c.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
    c.drawString(x*mm,y*mm,s)

def heading(page,size):
    text(15,263,'APRILTAG / PRINT TEST',17,True)
    text(15,255,f'tag36h11  |  Black outer square: {size} x {size} mm  |  Page {page} of 3',10)
    text(15,247,'US Letter 8.5 x 11 in  /  Actual size 100%  /  No Fit or Shrink',10,True)
    text(15,240,'Single-sided. Keep the white margin. Cut only at the outer corner marks.',9)

def tag(id,size,cx,cy):
    a=Image.open(SOURCE / f'tag36_11_{id:05d}.png').convert('L')
    assert a.size == (10,10)
    cell=size/8
    outer=cell*10
    x,y=cx-outer/2,cy-outer/2
    c.setFillColorRGB(1,1,1)
    c.rect(x*mm,y*mm,outer*mm,outer*mm,stroke=0,fill=1)
    c.setFillColorRGB(0,0,0)
    # Merge contiguous cells in each row, retaining sharp vector edges.
    for row in range(10):
        col=0
        while col<10:
            if a.getpixel((col,row))>=128:
                col+=1
                continue
            start=col
            while col<10 and a.getpixel((col,row))<128:
                col+=1
            c.rect((x+start*cell)*mm,(y+(9-row)*cell)*mm,(col-start)*cell*mm,cell*mm,stroke=0,fill=1)
    c.setStrokeColorRGB(.55,.55,.55)
    c.setLineWidth(.35)
    for px in (x,x+outer):
        for py in (y,y+outer):
            sx=-1 if px==x else 1
            sy=-1 if py==y else 1
            c.line((px+sx*.7)*mm,py*mm,(px+sx*3)*mm,py*mm)
            c.line(px*mm,(py+sy*.7)*mm,px*mm,(py+sy*3)*mm)
    text(x,y-7,f'ID {id}  |  {size} mm black square',10,True)
    if size==50:
        text(x,y-12,f'White field: {outer:g} x {outer:g} mm',9)
    manifest.append(dict(page=c.getPageNumber(),id=id,black_square_mm=size,white_field_mm=outer,center_mm=[cx,cy]))

def footer(size):
    text(15,29,f'Pose input: tag_size = {size/1000:.3f} m (black boundary; exclude white margin).',9)
    text(15,23,'Compare sizes separately: IDs repeat across sheets. Mount flat; avoid glare.',9)
    c.setStrokeColorRGB(0,0,0)
    c.setLineWidth(.6)
    c.line(15*mm,13*mm,115*mm,13*mm)
    for i in range(11):
        x=(15+i*10)*mm
        c.line(x,11*mm,x,(16 if i in (0,5,10) else 14.5)*mm)
    text(121,12,'100 mm scale check',9,True)

heading(1,50)
for id,cx,cy in [(2,58,192),(3,157.9,192),(4,58,96),(5,157.9,96)]:
    tag(id,50,cx,cy)
footer(50)
c.showPage()
for page,ids in [(2,[2,3]),(3,[4,5])]:
    heading(page,80)
    for id,cy in zip(ids,[181,71]):
        # Large fields fit within Letter with a full printer margin.
        tag(id,80,107.95,cy)
    text(15,234,'White field: 100 x 100 mm. Pose input: tag_size = 0.080 m. Same IDs as page 1.',9)
    c.showPage()
c.save()
reader=PdfReader(PDF)
assert len(reader.pages)==3
assert all(list(p.mediabox)==[0,0,612,792] for p in reader.pages)
(OUT/'AprilTag_Letter_50mm_80mm_Test_manifest.json').write_text(json.dumps(manifest,indent=2))
print(PDF)
