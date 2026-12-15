"""Independently check exported stencil locations and dimensions, then package."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import sys
import zipfile
sys.path.insert(0, r'C:/Users/xpliu/ECE445/tmp/uwb-gerber-viewer')
from gerbonara import GerberFile, LayerStack
from gerbonara.graphic_objects import Flash

R = Path(__file__).resolve().parents[1]
D = R / 'stencil_single'
F = D / 'fabrication'
m = json.loads((D / 'Build_Manifest.json').read_text())
paste = GerberFile.open(F / 'UWB_Carrier_Single_Stencil-F_Paste.gtp')
outline = GerberFile.open(F / 'UWB_Carrier_Single_Stencil-Edge_Cuts.gm1')
assert len(paste.objects) == 30
actual = []
for obj in paste.objects:
    assert isinstance(obj, Flash) and obj.polarity_dark
    (x0, y0), (x1, y1) = obj.bounding_box()
    actual.append(tuple(round(v, 5) for v in [obj.x, -obj.y, x1-x0, y1-y0]))
expected = [tuple(round(v, 5) for v in a['center_mm'] + a['bounding_size_mm']) for a in m['apertures']]
assert Counter(actual) == Counter(expected), (actual, expected)
assert len(outline.objects) == 4
assert all(abs(obj.aperture.diameter-.05) < 1e-6 for obj in outline.objects)
(x0, y0), (x1, y1) = outline.bounding_box()
assert abs(x1-x0-.05-32) < 1e-6 and abs(y1-y0-.05-40) < 1e-6
assert all(50 <= x-w/2 and x+w/2 <= 82 and 50 <= y-h/2 and y+h/2 <= 90 for x,y,w,h in actual)
for i, (x,y,w,h) in enumerate(actual):
    for X,Y,W,H in actual[i+1:]:
        assert abs(x-X) >= (w+W)/2 or abs(y-Y) >= (h+H)/2, 'Overlapping openings'
for name, sha in m['source_sha256'].items():
    assert hashlib.sha256((R/name).read_bytes()).hexdigest() == sha
stack = LayerStack(graphic_layers={('top','paste'): paste, ('mechanical','outline'): outline})
(D / 'Top_Stencil_Preview.svg').write_text(str(stack.to_svg(margin=3, drills=False,
    colors={'top paste': '#183f50', 'mechanical outline': '#969696'})), encoding='utf-8')
report = {'status': 'PASS - exported geometry, not thermal-process qualification',
          'apertures': 30, 'module_apertures': 16, 'small_component_apertures': 14,
          'pattern_copies': 1, 'board_reference_mm': [32, 40],
          'checks': ['Every Gerber flash center and bounding size matches selected native pad',
                     'All openings inside single board; no overlaps',
                     'Only four board outline reference lines',
                     'Single and panel PCB source hashes unchanged'],
          'files': {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(F.iterdir()) if f.suffix in ['.gtp', '.gm1', '.txt']}}
(D / 'Verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
zip_path = R.parent / 'UWB_Carrier_Single_Stencil.zip'
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(F.iterdir()):
        if f.suffix in ['.gtp', '.gm1', '.txt']:
            z.write(f, f.name)
with zipfile.ZipFile(zip_path) as z:
    assert z.testzip() is None and len(z.namelist()) == 3
print(json.dumps(report, indent=2))
print('Stencil archive: ' + str(zip_path))
