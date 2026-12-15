"""Publish the scoped review without changing CAD or overwriting the earlier archive."""
from pathlib import Path
import base64, csv, hashlib, html, json, re, zipfile

root = Path(__file__).resolve().parents[1]
r = root / 'v0.4'
o = r / 'review/preflight'
summary = json.loads((o / 'Summary.json').read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for name, expected in summary['native_hashes'].items():
    assert sha(r / name) == expected, name
assert sha(r / 'review/Netlist.xml') == summary['netlist_sha256']

def render_text(path):
    parts = []
    for para in path.read_text(encoding='utf-8').split('\n\n'):
        lines = para.strip().splitlines()
        if not lines:
            continue
        if len(lines) == 1 and (lines[0].isupper() or re.match(r'^\d+\. ', lines[0])):
            parts.append('<h2>' + html.escape(lines[0]) + '</h2>')
        else:
            parts.append('<p>' + html.escape('\n'.join(lines)) + '</p>')
    return '\n'.join(parts)

figures = []
for name, caption in [
    ('Power_Sensitivity', 'Assumed interconnect impedance; not a converter-control-loop simulation.'),
    ('Motor_Transient', 'Prescribed back EMF; not measured motor behavior or chassis dynamics.'),
    ('Regeneration_Bound', 'Energy-transfer bound; no absorbing source, losses or protection modeled.'),
    ('Diode_Thermal', 'Assumed thermal resistances; actual board thermal resistance is unknown.')]:
    data = base64.b64encode((o / (name + '.png')).read_bytes()).decode()
    figures.append(f'<figure><img alt="{html.escape(caption)}" src="data:image/png;base64,{data}"><figcaption>{html.escape(caption)}</figcaption></figure>')
page = '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Team 55 | v0.4 pre-fabrication review</title>
<style>body{font:16px/1.65 system-ui,sans-serif;color:#182b3b;background:#f3f5f7;margin:0}
main{max-width:1020px;margin:32px auto;background:white;padding:36px;border-radius:12px}
h1{font-size:32px;line-height:1.2}h2{margin-top:32px;font-size:19px;color:#173c58}
p{white-space:pre-line;overflow-wrap:anywhere}a{color:#075e91}.status{border-left:5px solid #ad6614;background:#fff5e6;padding:16px}
img{width:100%;height:auto}figure{margin:28px 0}figcaption{color:#506070;font-size:14px}
@media print{body{background:white}main{margin:0;padding:0}figure{break-inside:avoid}}
</style><main><h1>v0.4 pre-fabrication review</h1>
<p class="status"><strong>Manufacturing consistency passes. Operational qualification remains open.</strong><br>
Native CAD unchanged. Measurements are still required; no full-robot validation is claimed.</p>
<p><a href="Bench_Test_Plan.txt">Bench test procedure</a> · <a href="Bench_Results.csv">Measurement log template</a> ·
<a href="Summary.json">Analysis summary</a> · <a href="Vendor_Model_Status.json">Vendor-model failure evidence</a></p>'''
page += render_text(o / 'Report.txt')
page += '<h2>Illustrative sensitivity plots</h2>' + '\n'.join(figures) + '</main></html>'
(o / 'Report.html').write_text(page, encoding='utf-8')
log = o / 'Bench_Results.csv'
if not log.exists():
    with log.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Test_ID','Date','Module_or_board_ID','Input_V_at_module','Input_current_limit_A','Input_CV_or_CC','Load_A_or_step','Load_slew','Output_min_V','Output_max_V','Ripple_pp_mV','Duration_s','Ambient_C','Measured_surface_C','Probe_and_bandwidth','Waveform_file','Status','Observations'])
        for test in ['A_3V3_startup','A_3V3_0p93A','A_3V3_step_0p3_to_1p2','B_5V_step','C_6V_step','D_reset_sequence','D_D1_thermal','E_motor_bus','F_I2C','F_UWB_voltage']:
            w.writerow([test] + [''] * 15 + ['NOT TESTED',''])

manifest_path = r / 'review/Release_Manifest.json'
manifest = json.loads(manifest_path.read_text())
manifest['revision'] += ' / PREFLIGHT' if 'PREFLIGHT' not in manifest['revision'] else ''
manifest['functional_status'] = '38 earlier scoped checks pass; extended sensitivity analysis completed with open findings; TI vendor transient incomplete; physical qualification and firmware OPEN'
manifest['release_status'] = summary['release_recommendation']
manifest['previous_revision'] = '../Team55_v0.4.zip'
manifest['preflight_document_backup'] = '../v0.4_history/Before_Preflight_Review/'
manifest['preflight_cad_changes'] = False
def include(p):
    return p.is_file() and p.suffix not in ['.kicad_prl', '.lck', '.bak'] and not p.name.startswith('~') and '__pycache__' not in p.parts
files = sorted(p for p in r.rglob('*') if include(p) and p != manifest_path)
manifest['sha256'] = {p.relative_to(r).as_posix(): sha(p) for p in files}
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')

archive = root / 'Team55_v0.4_PREFLIGHT_REVIEW_Project.zip'
extras = [root / 'tools' / n for n in ['export_v04.py','check_v04.py','check_v04_exports.py','check_v04_diode.py','check_v04_capacitors.py','verify_v04_functional.py','parts_v04.py','build_schematic.py','v04_geometry.py','preflight_v04.py','preflight_v04_reset.py','preflight_v04_copper.py','probe_v04_vendor_model.py','package_v04_preflight.py']]
extras += [root / 'v0.4_history' / n / 'Robot_V1.kicad_pcb' for n in ['Before_SBM1040','Before_CAP_UNIVERSAL']]
extras += list((root / 'v0.4_history/Before_Preflight_Review').rglob('*'))
# Include the preserved v0.3 inputs actually hashed by the read-only checker.
extras += [root / 'v0.3' / n for n in json.loads((r / 'review/Design_Input_Hashes.json').read_text())]
files += [manifest_path] + [p for p in extras if include(p)]
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(set(files)):
        z.write(p, p.relative_to(root).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name, expected in manifest['sha256'].items():
        assert hashlib.sha256(z.read('v0.4/' + name)).hexdigest() == expected, name
print(json.dumps({'archive': str(archive), 'bytes': archive.stat().st_size, 'sha256': sha(archive), 'manifest_files_verified': len(manifest['sha256']), 'native_cad_unchanged': True}, indent=2))
