"""Read exported Gerbers/drills independently and render the actual upload data."""
from pathlib import Path
import sys,json,hashlib,collections
sys.path.insert(0,r'C:/Users/xpliu/ECE445/tmp/uwb-gerber-viewer')
from gerbonara import LayerStack
R=Path(__file__).resolve().parents[1]/'panel_2up';F=R/'fabrication'
stack=LayerStack.open(F)
required={('top','copper'),('bottom','copper'),('top','mask'),('bottom','mask'),('top','silk'),('bottom','silk'),('mechanical','outline')}
assert required<=set(stack.graphic_layers),stack.graphic_layers.keys()
for key in [('top','copper'),('bottom','copper'),('top','mask'),('bottom','mask')]:assert len(stack.graphic_layers[key].objects)>0
assert len(stack.drill_npth.objects)==24
assert len(stack.drill_pth.objects)==38
edge=stack.graphic_layers[('mechanical','outline')]
assert len(edge.objects)==16
# Profile aperture is 0.05 mm, so rendered bounding box includes 0.025 mm at each edge.
bounds=edge.bounding_box();width=bounds[1][0]-bounds[0][0]-.05;height=bounds[1][1]-bounds[0][1]-.05
assert abs(width-66)<1e-6 and abs(height-40)<1e-6,(width,height,bounds)
npth_diameters=collections.Counter(round(o.tool.diameter,4) for o in stack.drill_npth.objects)
assert npth_diameters=={.6:20,3.2:4},npth_diameters
for side in ['top','bottom']:
    (R/('Gerber_'+side+'.svg')).write_text(str(stack.to_pretty_svg(side=side,margin=1,use=False)),encoding='utf-8')
files={f.name:{'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in sorted(F.iterdir()) if f.is_file()}
result={'status':'PASS - EXPORTED GERBER/DRILL PARSE','layers':[list(k) for k in sorted(stack.graphic_layers)],'profile_mm':[round(width,6),round(height,6)],'profile_primitives':16,'pth_count_including_slots':38,'npth_count':24,'npth_diameters_mm':dict(npth_diameters),'files':files}
(R/'Export_Verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2))
