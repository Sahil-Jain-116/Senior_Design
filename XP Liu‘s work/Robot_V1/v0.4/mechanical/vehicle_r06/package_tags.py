"""Package the unchanged, validated R06 optical targets independently of the vehicle."""
from pathlib import Path
import csv, io, json, zipfile, hashlib

ROOT=Path(__file__).resolve().parent
tags=json.loads((ROOT/'tag_layout.json').read_text())['tags']
patterns=json.loads((ROOT/'tag_patterns.json').read_text())
manifest=json.loads((ROOT/'parts_manifest.json').read_text())
decodes=json.loads((ROOT/'tag_decode_checks.json').read_text())
meshes={p['file']:p for p in json.loads((ROOT/'mesh_checks.json').read_text())}
plates={p['file']:p for p in json.loads((ROOT/'plate_checks.json').read_text())}
assert [t['id'] for t in tags]==list(range(18))
assert len({json.dumps(t['pixels']) for t in patterns})==18
assert all(t['id']==t['decoded_id'] for t in decodes) and len(decodes)==18
assert sum(t['tag_size_m']==.05 for t in tags)==6
assert sum(t['tag_size_m']==.08 for t in tags)==12
rows=io.StringIO(newline='')
w=csv.writer(rows)
w.writerow(['robot','id','face_vehicle_perspective','detection_edge_mm','white_field_mm','carrier_outer_mm','carrier_thickness_mm','black_inlay_thickness_mm'])
for t in tags:w.writerow([t['robot'],t['id'],t['face'],round(t['tag_size_m']*1000,1),round(t['white_field_m']*1000,1),round(t['carrier_m']*1000,1),3.2,1.2])
(ROOT/'TAG_PRINT_MAP.csv').write_text(rows.getvalue(),encoding='utf-8')

def package(filename,ids,plate_names):
    part_names=[p['name'] for p in manifest if p.get('tag_id') in ids]
    coupons=['FIT_slide_guide','FIT_slide_card','FIT_white_pocket','FIT_black_inlay']
    checks=[]
    with zipfile.ZipFile(ROOT/filename,'w',zipfile.ZIP_DEFLATED)as z:
        z.write(ROOT/'TAG_PRINT_AND_ASSEMBLE.txt','START_HERE.txt')
        z.write(ROOT/'TAG_PRINT_MAP.csv','TAG_PRINT_MAP.csv')
        for n in plate_names:
            assert plates[n]['fits_A2L'] and not plates[n]['footprint_overlap']
            z.write(ROOT/'print_plates'/n,'print_plates/'+n)
        for n in part_names+coupons:
            p=ROOT/'stl'/(n+'.stl');c=meshes[p.name]
            assert c['watertight'] and c['components']==1 and c['positive_volume'] and c['fits_A2L']
            folder='fit_coupons' if n.startswith('FIT_') else 'stl'
            z.write(p,folder+'/'+p.name)
            checks.append({'file':folder+'/'+p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
        for tid in sorted(ids):
            p=ROOT/'tag_sources'/f'cad_tag_{tid:02d}_check.png'
            assert p.exists();z.write(p,'face_reference/'+p.name)
        for n in ['tag_layout.json','tag_patterns.json','tag_decode_checks.json']:
            z.write(ROOT/n,'metadata/'+n)
        z.writestr('PACKAGE_CONTENTS.json',json.dumps({'revision':'R06 unchanged target geometry','tag_ids':sorted(ids),'print_plate_count':len(plate_names),'files':checks},indent=2))
    with zipfile.ZipFile(ROOT/filename)as z:assert z.testzip() is None
    print(filename,(ROOT/filename).stat().st_size,'bytes;',len(ids),'unique tags;',len(part_names),'target STL parts')

package('ECE445_Tags_First_Two.zip',{0,3},['FIRST_TAG_WHITE.3mf','FIRST_TAG_BLACK.3mf'])
package('ECE445_Tags_All_18.zip',set(range(18)),[f'{r}_{c}.3mf' for r in 'ABC' for c in ['WHITE','BLACK']])
