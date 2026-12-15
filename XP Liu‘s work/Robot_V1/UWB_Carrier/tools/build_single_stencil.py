"""Export user-approved single-carrier paste artwork without changing PCB sources."""
from pathlib import Path
import collections
import hashlib
import json
import subprocess
import pcbnew as p

R = Path(__file__).resolve().parents[1]
D = R / 'stencil_single'
F = D / 'fabrication'
F.mkdir(parents=True, exist_ok=True)
source = R / 'UWB_Carrier.kicad_pcb'
panel = R / 'panel_2up/UWB_Carrier_2up.kicad_pcb'
digest = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
before = {str(f.relative_to(R)): digest(f) for f in [source, panel]}
assert before[source.name] == '630b4bb002bb85fc7d214de4f4da4b20d396b9b1178eda1dc20938a5ade272c3'
board = p.LoadBoard(str(source))
selected = {'U1': 16, 'C3': 2, 'R1': 2, 'R2': 2, 'D1': 2, 'D2': 2, 'SW1': 4}
apertures = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    for pad in fp.Pads():
        layers = pad.GetLayerSet()
        layers.RemoveLayer(p.F_Paste)
        layers.RemoveLayer(p.B_Paste)
        if ref in selected:
            assert pad.GetAttribute() == p.PAD_ATTRIB_SMD
            layers.AddLayer(p.F_Paste)
            pad.SetLocalSolderPasteMargin(0)
            pad.SetLocalSolderPasteMarginRatio(0.0)
            pos, size = pad.GetPosition(), pad.GetSize()
            angle = pad.GetOrientationDegrees() % 180
            assert min(abs(angle), abs(angle-90), abs(angle-180)) < 1e-6
            w, h = p.ToMM(size.x), p.ToMM(size.y)
            if abs(angle-90) < 1e-6:
                w, h = h, w
            apertures.append({'reference': ref, 'pad': pad.GetNumber(),
                              'center_mm': [p.ToMM(pos.x), p.ToMM(pos.y)],
                              'bounding_size_mm': [w, h]})
        pad.SetLayerSet(layers)
    # This derivative is artwork only; include approved optional indicators/button.
    if ref in selected:
        fp.SetDNP(False)
assert dict(collections.Counter(a['reference'] for a in apertures)) == selected
assert len(apertures) == 30
derived = D / 'UWB_Carrier_Single_Stencil.kicad_pcb'
p.SaveBoard(str(derived), board)
subprocess.run([r'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe', 'pcb', 'export',
                'gerbers', '--layers', 'F.Paste,Edge.Cuts', '--no-netlist',
                '-o', str(F) + '/', str(derived)], check=True)
assert all(digest(R / f) == sha for f, sha in before.items())
report = {'source_sha256': before, 'derivative_sha256': digest(derived),
          'unit_size_mm': [32, 40], 'pattern_copies': 1, 'side': 'top',
          'aperture_count': 30, 'counts_by_reference': selected,
          'excluded_references': ['C4', 'J1', 'J2', 'H1', 'H2'],
          'aperture_geometry': 'Existing pad geometry, 1:1, zero paste expansion',
          'apertures': apertures,
          'process_status': 'Foil thickness, frame and MAUWBM thermal profile unqualified; no order submitted'}
(D / 'Build_Manifest.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('Exported one top-side pattern: 30 apertures. PCB sources unchanged.')
