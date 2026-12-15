"""Independently parse PROTO1 Gerbers/Excellon and render the actual exports."""
from pathlib import Path
import json, hashlib, collections, warnings
import gerbonara, cairosvg
ROOT=Path(__file__).resolve().parents[1]/'v0.3';folder=ROOT/'manufacturing_PROTO1';review=ROOT/'review'
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always');stack=gerbonara.LayerStack.open(folder)
messages=[str(w.message) for w in caught]
expected={('top',x) for x in ['copper','mask','silk','paste']}|{('bottom',x) for x in ['copper','mask','silk','paste']}|{('mechanical','outline')}
assert set(stack.graphic_layers)==expected
assert len(stack.outline.objects)==4
points=set()
for line in stack.outline.objects:
    points.add((round(line.x1,4),round(line.y1,4)));points.add((round(line.x2,4),round(line.y2,4)))
assert points=={(50,-50),(150,-50),(150,-150),(50,-150)},points
native=json.loads((review/'PCB_Geometry.json').read_text())['native_drill_counts']
assert len(stack.drill_pth.objects)==native['plated'] and len(stack.drill_npth.objects)==native['nonplated']
diameters=collections.Counter(round(o.aperture.diameter,3) for o in stack.drill_pth.objects)
assert min(diameters)==.3
mounts=[(round(o.x,3),round(o.y,3)) for o in stack.drill_npth.objects if round(o.aperture.diameter,3)==3.2]
assert set(mounts)=={(54,-54),(146,-54),(54,-134),(146,-134)}
assert not stack.graphic_layers['bottom','paste'].objects
assert not stack.graphic_layers['bottom','silk'].objects
for (side,kind),layer in stack.graphic_layers.items():
    # Plain single-layer SVG avoids unsupported compositing filters in Cairo.
    svg=str(layer.to_svg(margin=2,force_bounds=((50,-150),(150,-50)),fg='#123B32',bg='white'))
    name=f'Gerber_{side}_PROTO1' if kind=='copper' else f'Gerber_{side}_{kind}_PROTO1'
    if kind=='copper':(review/f'{name}.svg').write_text(svg)
    cairosvg.svg2png(bytestring=svg.encode(),write_to=str(review/f'{name}.png'),output_width=1700,output_height=1700,background_color="white")
report={'status':'PASS for listed export checks only; PROTO1 ENGINEERING SAMPLE','parser':'gerbonara independent Gerber/Excellon parser','layers':{str(k):len(v.objects) for k,v in stack.graphic_layers.items()},'outline_centerline_mm':[100,100],'outline_contour_segments':4,'plated_holes_and_slots':native['plated'],'nonplated_holes':native['nonplated'],'plated_drill_diameters_mm':dict(diameters),'M3_holes':mounts,'empty_bottom_paste_and_silk':'Expected: no bottom assembly or bottom silk','parser_warnings':messages,'warning_disposition':'KiCad emits G90 immediately after the Excellon header. Parsed successfully as absolute coordinates; no geometry conversion or source modification performed.','sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir()) if p.is_file()}}
(review/'Manufacturing_Check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ['sha256','parser_warnings','layers']},indent=2))
