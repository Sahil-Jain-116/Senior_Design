"""User-approved four-Tag revision, retaining the locked small rail section."""
import adsk.core as c,adsk.fusion as f,adsk,json,traceback
from pathlib import Path
P=Path('C:/Users/xpliu/ECE445/ECE445/Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_a')
try:
    app=c.Application.get();d=f.Design.cast(app.activeProduct);r=d.rootComponent
    shell=next(o.component for o in r.occurrences if o.component.name.startswith('06_'))
    base=next(o.component for o in r.occurrences if o.component.name.startswith('01_'))
    suppressed=[]
    for co in [shell,base]:
        for feat in reversed(list(co.features.extrudeFeatures)):
            if feat.name.startswith(('front_left ','front_right ','Front Tag rail deck relief')):
                feat.isSuppressed=True;suppressed.append(feat.name)
    for o in list(r.occurrences):
        if o.component.name.startswith(('REF_TAG_front_left','REF_TAG_front_right')):o.deleteMe()
    layouts=[x for x in json.loads((P/'tag_layout_interfaces.json').read_text()) if not x[0].startswith('front_')]
    (P/'tag_layout_interfaces.json').write_text(json.dumps(layouts,indent=2))
    rows=json.loads((P/'tag_layout.json').read_text())
    for row in rows:
        row['installed']=not row['face'].startswith('front_')
        if row['face']=='right':row['id']=6*(ord(row['robot'])-65);row['new_small_print_needed']=False;row['source']='Reuse original front small Tag, remapped to right side'
        elif row['face']=='left':row['id']=6*(ord(row['robot'])-65)+1;row['new_small_print_needed']=False;row['source']='Reuse original front small Tag, remapped to left side'
    # Historical front entries are not installed and are kept separately.
    (P/'retired_front_tag_positions.json').write_text(json.dumps([x for x in rows if not x['installed']],indent=2))
    (P/'tag_layout.json').write_text(json.dumps([x for x in rows if x['installed']],indent=2))
    for xx in [109.6,-113]:rect(shell,'Side Tag lower carrier beam clearance',xx,65.5,3.4,69,1.5,69,'cut')
    d.computeAll();app.activeViewport.refresh();adsk.doEvents()
    (P/'four_tag_revision.json').write_text(json.dumps({'suppressed_obsolete_features':suppressed,'front_tags':0,'side_tags':2,'rear_tags':2,'original_tag_files_modified':False},indent=2))
    exec(compile((P/'fusion_check.py').read_text(),'M07_four_tag_check.py','exec'))
except:
    (P/'four_tag_error.txt').write_text(traceback.format_exc());print(traceback.format_exc())
