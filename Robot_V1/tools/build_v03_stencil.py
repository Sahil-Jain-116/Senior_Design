"""Export and verify a default-population stencil without editing the native PCB."""
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import shutil
import subprocess
import tempfile

import cairosvg
from gerbonara import GerberFile

ROOT = Path(__file__).resolve().parents[1] / 'v0.3'
KICAD = Path('C:/Program Files/KiCad/10.0/bin')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def geometry(path):
    layer = GerberFile.open(path)
    # Compare rendered primitives, independent of Gerber aperture numbering.
    return Counter(repr(list(obj.to_primitives())) for obj in layer.objects)


def main():
    board = ROOT / 'Robot_V1.kicad_pcb'
    original_hash = digest(board)
    with (ROOT / 'BOM_PROTO1.csv').open(encoding='utf-8-sig', newline='') as f:
        dnp = sorted(row['Reference'] for row in csv.DictReader(f) if row['Assembly'] == 'DNP')
    destination = ROOT / 'stencil_PROTO1'
    destination.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='robot_v03_stencil_') as temp:
        temporary = Path(temp)
        worker = temporary / 'prepare.py'
        worker.write_text('''import json, sys
from pathlib import Path
import pcbnew
source, target, expected, mode = sys.argv[1:]
expected = set(json.loads(expected))
board = pcbnew.LoadBoard(source)
assert {f.GetReference() for f in board.GetFootprints() if f.IsDNP()} == expected
for footprint in list(board.GetFootprints()):
    remove = (mode == 'populated' and footprint.IsDNP()) or (mode == 'dnp' and not footprint.IsDNP())
    if remove:
        board.Remove(footprint)
folder = Path(target) / mode
folder.mkdir()
pcbnew.SaveBoard(str(folder / 'Robot_V1.kicad_pcb'), board)
''', encoding='utf-8')
        exports = {}
        for mode in ('full', 'populated', 'dnp'):
            subprocess.run([str(KICAD / 'python.exe'), str(worker), str(board), str(temporary), json.dumps(dnp), mode], check=True, capture_output=True)
            folder = temporary / mode
            subprocess.run([str(KICAD / 'kicad-cli.exe'), 'pcb', 'export', 'gerbers',
                            '--layers', 'F.Paste', '--disable-aperture-macros',
                            '-o', str(folder / 'export') + '/', str(folder / 'Robot_V1.kicad_pcb')], check=True)
            exports[mode] = folder / 'export/Robot_V1-F_Paste.gtp'
        full, populated, omitted = (geometry(exports[key]) for key in ('full', 'populated', 'dnp'))
        assert full == geometry(ROOT / 'manufacturing_PROTO1/Robot_V1-F_Paste.gtp'), 'Existing paste export is stale'
        assert full == populated + omitted, 'Unexpected geometry change'
        assert sum(omitted.values()) == 2 * len(dnp) == 12
        output = destination / 'Robot_V1_Default_F_Paste.gtp'
        shutil.copyfile(exports['populated'], output)
        assert geometry(output) == populated
    assert digest(board) == original_hash, 'Native PCB changed'
    outline = destination / 'Robot_V1-Edge_Cuts.gm1'
    shutil.copyfile(ROOT / 'manufacturing_PROTO1/Robot_V1-Edge_Cuts.gm1', outline)
    layer = GerberFile.open(output)
    svg = str(layer.to_svg(margin=2, force_bounds=((50, -150), (150, -50)), fg='#123B32', bg='white'))
    cairosvg.svg2png(bytestring=svg.encode(), write_to=str(destination / 'Top_Stencil_Preview.png'),
                    output_width=1700, output_height=1700, background_color='white')
    (destination / 'README_STENCIL_PROTO1.txt').write_text('''TEAM 55 - ROBOT V1 v0.3 - DEFAULT-POPULATION TOP STENCIL - PROTO1

Stencil aperture file: Robot_V1_Default_F_Paste.gtp
Board outline reference: Robot_V1-Edge_Cuts.gm1 (100 x 100 mm).
Use this top stencil file instead of manufacturing_PROTO1/Robot_V1-F_Paste.gtp.
The manufacturing folder retains the complete native paste layer for reference.
No bottom stencil is required; there are no bottom-side paste apertures.

R11, R12, R13, R14, R44 and R45 are DNP: their 12 openings are omitted.
All other paste geometry, including segmented exposed-pad windows, is unchanged.
Through-hole terminals and headers are soldered separately after SMT reflow.
Gerber coordinates match the PCB exports. Do not mirror, scale, add a global
aperture reduction, or replace segmented exposed-pad windows with a solid opening.
Top_Stencil_Preview.png is a visual reference, not manufacturing artwork.

Confirm stencil foil thickness, frame/outer size, alignment method and aperture
release with the stencil provider before ordering. These mechanical/process
parameters are not specified by a paste Gerber. Follow PCB_Review_Report.txt
and Prototype1_Release.txt for the owner-authorized five-board prototype scope.
Regenerate with tools/build_v03_stencil.py after native PCB or population changes.
''', encoding='utf-8')
    report = {'status': 'PASS: population and aperture geometry checks; PROTO1',
              'native_board_sha256': original_hash, 'omitted_references': dnp,
              'full_paste_objects': sum(full.values()), 'stencil_objects': sum(populated.values()),
              'omitted_objects': sum(omitted.values()),
              'checks': ['Fresh native paste matches existing manufacturing paste',
                         'BOM DNP references match native PCB DNP flags',
                         'Stencil plus DNP-only geometry equals full paste geometry',
                         'Native board bytes unchanged; output parsed independently'],
              'sha256': {p.name: digest(p) for p in sorted(destination.iterdir()) if p.is_file()}}
    (ROOT / 'review/Stencil_Check.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'sha256'}, indent=2))


if __name__ == '__main__':
    main()
