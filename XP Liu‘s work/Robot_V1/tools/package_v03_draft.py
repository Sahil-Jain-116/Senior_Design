"""Verify export integrity and package the owner-authorized first engineering prototype."""
from pathlib import Path
import csv
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1] / 'v0.3'


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manufacturing = ROOT / 'manufacturing_PROTO1'
    check = json.loads((ROOT / 'review/Manufacturing_Check.json').read_text())
    for name, expected in check['sha256'].items():
        assert sha256(manufacturing / name) == expected, name
    stencil = ROOT / 'stencil_PROTO1'
    stencil_check = json.loads((ROOT / 'review/Stencil_Check.json').read_text())
    assert sha256(ROOT / 'Robot_V1.kicad_pcb') == stencil_check['native_board_sha256']
    for name, expected in stencil_check['sha256'].items():
        assert sha256(stencil / name) == expected, name
    job = json.loads((manufacturing / 'Robot_V1-job.gbrjob').read_text())
    for entry in job['FilesAttributes']:
        assert (manufacturing / entry['Path']).is_file(), entry
    for name, expected in json.loads((ROOT / 'generated_manifest.json').read_text()).items():
        # The generator guards normalized UTF-8 text across Windows/Git EOLs.
        normalized = (ROOT / name).read_text(encoding='utf-8').encode('utf-8')
        assert hashlib.sha256(normalized).hexdigest() == expected, name
    drc = json.loads((ROOT / 'review/PCB_DRC.json').read_text())
    for key in ('violations', 'unconnected_items', 'schematic_parity'):
        assert not drc[key], key
    erc = json.loads((ROOT / 'review/ERC.json').read_text())
    assert all(not sheet['violations'] for sheet in erc['sheets'])

    # Read-back check only; the workbook is authored with artifact-tool.
    from openpyxl import load_workbook
    with (ROOT / 'BOM_PROTO1.csv').open(newline='', encoding='utf-8-sig') as f:
        rows = list(csv.reader(f))
    workbook = load_workbook(ROOT / 'BOM_PROTO1.xlsx', read_only=True, data_only=True)
    actual = list(workbook.active.iter_rows(min_row=6, max_row=5+len(rows[1:]), values_only=True))
    assert len(rows[1:]) == len(actual) == 153
    for expected, observed in zip(rows[1:], actual):
        assert expected == [str(value) if value is not None else '' for value in observed], expected[0]
    workbook.close()

    archive = ROOT / 'Team55_Robot_V1_v0.3_PROTO1.zip'
    included = sorted(manufacturing.iterdir()) + sorted(stencil.iterdir()) + [ROOT / 'review' / name for name in (
        'PCB_Review_Report.txt', 'Manufacturing_Check.json', 'Drill_Report.txt',
        'Assembly_and_Bringup.txt', 'Directional_Layout_Review.txt',
        'Harness_Pinout.csv', 'Placement_PROTO1.csv', 'Stencil_Check.json', 'Prototype1_Release.txt')]
    included += [ROOT / name for name in ('README.md', 'BOM_PROTO1.csv', 'BOM_PROTO1.xlsx',
                 'Connections.csv', 'GPIO.csv', 'fp-lib-table', 'sym-lib-table',
                 'Robot_V1.kicad_pro', 'Robot_V1.kicad_pcb', 'Robot_V1.kicad_sym')]
    included += sorted(ROOT.glob('*.kicad_sch'))
    for directory in ('Robot_V1.pretty', 'Robot_V1.3dshapes'):
        included += sorted(p for p in (ROOT / directory).rglob('*') if p.is_file())
    included += [ROOT / 'review' / name for name in ('Robot_V1_v0.3.pdf',
                 'PCB_Layers_PROTO1.pdf', 'PCB_3D_PROTO1.png', 'PCB_3D_TOP_PROTO1.png',
                 'PCB_3D_BOTTOM_PROTO1.png', 'Verification.txt', 'ERC.json', 'PCB_DRC.json',
                 'PCB_Geometry.json', 'Power_Bounds.json')]
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        z.comment = b'Team 55 Robot V1 v0.3 PROTO1 - ENGINEERING SAMPLE'
        for path in included:
            assert path.is_file()
            z.write(path, path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(included)
        assert len(set(z.namelist())) == len(included)
        assert not any('draft' in name.lower() for name in z.namelist())
        for path in included:
            assert hashlib.sha256(z.read(path.relative_to(ROOT).as_posix())).hexdigest() == sha256(path)

    files = [p for p in ROOT.iterdir() if p.is_file() and (
        p.suffix in ('.kicad_pro', '.kicad_pcb', '.kicad_sch', '.kicad_sym', '.csv', '.xlsx', '.zip')
        or p.name in ('.gitattributes', 'README.md', 'fp-lib-table', 'sym-lib-table', 'generated_manifest.json'))]
    for directory in ('Robot_V1.pretty', 'Robot_V1.3dshapes', 'manufacturing_PROTO1', 'stencil_PROTO1'):
        files.extend(p for p in (ROOT / directory).rglob('*') if p.is_file())
    historical = {'PCB_PAUSE_GIT_STATUS.txt', 'PCB_V03_PAUSE_CHECKPOINT_2026-10-08.md',
                  'Pre_PCB_Checklist.txt', 'Delivery_SHA256.json'}
    files.extend(p for p in (ROOT / 'review').iterdir() if p.is_file() and p.name not in historical)
    manifest = {
        'status': 'PROTO1 - OWNER-AUTHORIZED FIVE-BOARD FABRICATION RUN',
        'scope': 'Current native design, libraries, BOM, evidence and exports; historical WIP excluded.',
        'hash_policy': 'Exact bytes for manufacturing_PROTO1, stencil_PROTO1 and binary files; UTF-8 text normalized to LF for other files, to survive Git checkout line endings.',
        'archive_verified': archive.name,
        'archive_entries': len(included),
        'sha256': {},
    }
    binary_suffixes = {'.pdf', '.png', '.xlsx', '.zip'}
    for path in sorted(set(files)):
        data = path.read_bytes() if (path.parent in (manufacturing, stencil) or path.suffix in binary_suffixes) else path.read_text(encoding='utf-8').encode('utf-8')
        manifest['sha256'][path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    (ROOT / 'review/Delivery_SHA256.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: export hashes, job references, generator guards, ERC/DRC, {len(actual)} BOM rows; '
          f'{len(included)} ZIP entries verified; {len(manifest["sha256"])} delivery hashes.')


if __name__ == '__main__':
    main()
