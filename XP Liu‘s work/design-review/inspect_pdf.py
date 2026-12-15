from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image,ImageOps,ImageDraw
r=Path(__file__).parent
p=pdfium.PdfDocument(r/'ECE445_Design_Document_2026-10-02.pdf')
out=r/'rendered';out.mkdir(exist_ok=True)
texts=[]
for i,page in enumerate(p):
    im=page.render(scale=1.4).to_pil();im.save(out/f'page-{i+1:02}.png')
    texts.append(f'\nPAGE {i+1}\n'+page.get_textpage().get_text_range())
(out/'text.txt').write_text('\n'.join(texts),encoding='utf-8')
for start in range(0,len(p),8):
    sheet=Image.new('RGB',(1400,1900),'#bcc2ca');dr=ImageDraw.Draw(sheet)
    for j in range(start,min(start+8,len(p))):
        im=Image.open(out/f'page-{j+1:02}.png');im.thumbnail((680,435))
        x=(j-start)%2*700+(700-im.width)//2;y=(j-start)//2*475+25
        sheet.paste(im,(x,y));dr.text((x,y-18),str(j+1),fill='black')
    sheet.save(out/f'contact-{start+1}.png')
print('pages',len(p));print([(i+1,len(t)) for i,t in enumerate(texts)])
