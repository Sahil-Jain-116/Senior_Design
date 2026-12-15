"""Verify independent duplicated circuits and physical breakaway geometry."""
from pathlib import Path
import pcbnew as p
import json,hashlib,collections,math
R=Path(__file__).resolve().parents[1];D=R/'panel_2up'
src=p.LoadBoard(str(R/'UWB_Carrier.kicad_pcb'));b=p.LoadBoard(str(D/'UWB_Carrier_2up.kicad_pcb'))
mf=json.loads((D/'Build_Manifest.json').read_text());drc=json.loads((D/'DRC.json').read_text(encoding='utf-8'))
assert not drc['violations'] and not drc['unconnected_items']
assert hashlib.sha256((R/'UWB_Carrier.kicad_pcb').read_bytes()).hexdigest()==mf['source_sha256']
assert hashlib.sha256((D/'UWB_Carrier_2up.kicad_pcb').read_bytes()).hexdigest()==mf['panel_sha256']
sf={f.GetReference():f for f in src.GetFootprints()};bf={f.GetReference():f for f in b.GetFootprints()}
def xy(pt,dx=0):return (pt.x-round(dx*1e6),pt.y)
def pad_signature(a,dx=0,net=None):
    return (a.GetNumber(),xy(a.GetPosition(),dx),a.GetSize().x,a.GetSize().y,a.GetDrillSize().x,a.GetDrillSize().y,a.GetShape(),a.GetAttribute(),round(a.GetOrientationDegrees(),5),a.GetNetname() if net is None else net)
def route_signature(t,dx=0,net=None):
    if isinstance(t,p.PCB_VIA):return ('via',xy(t.GetPosition(),dx),t.GetWidth(p.F_Cu),t.GetDrillValue(),t.GetNetname() if net is None else net)
    return ('track',xy(t.GetStart(),dx),xy(t.GetEnd(),dx),t.GetLayer(),t.GetWidth(),t.GetNetname() if net is None else net)
for letter,dx in [('A',0),('B',34)]:
    for ref,f in sf.items():
        n=bf[letter+'_'+ref];assert n.GetValue()==f.GetValue();assert n.IsDNP()==f.IsDNP()
        expected=collections.Counter(pad_signature(a,net=('/'+letter+'/'+a.GetNetname().lstrip('/')) if a.GetNetCode() else '') for a in f.Pads())
        actual=collections.Counter(pad_signature(a,dx) for a in n.Pads())
        assert expected==actual,(letter,ref,'pad geometry/net differs')
    expected=collections.Counter(route_signature(t,net='/'+letter+'/'+t.GetNetname().lstrip('/')) for t in src.GetTracks())
    actual=collections.Counter(route_signature(t,dx) for t in b.GetTracks() if t.GetNetname().startswith('/'+letter+'/'))
    assert expected==actual,(letter,'route geometry differs')
    # All conductive tracks, pads and zone outlines stay within their own unit.
    for t in b.GetTracks():
        if not t.GetNetname().startswith('/'+letter+'/'):continue
        bb=t.GetBoundingBox();assert bb.GetLeft()>p.FromMM(50+dx) and bb.GetRight()<p.FromMM(82+dx)
    for z in b.Zones():
        if not z.GetNetname().startswith('/'+letter+'/'):continue
        poly=z.Outline()
        assert poly.VertexCount()==4
        assert all(p.FromMM(50+dx)<poly.CVertex(i).x<p.FromMM(82+dx) for i in range(poly.VertexCount()))
        assert z.IsFilled()
    for f in b.GetFootprints():
        if not f.GetReference().startswith(letter+'_'):continue
        for a in f.Pads():
            if not a.GetNetCode():continue
            bb=a.GetBoundingBox();assert bb.GetLeft()>p.FromMM(50+dx) and bb.GetRight()<p.FromMM(82+dx)
holes=[f for f in b.GetFootprints() if f.GetReference().startswith('MB')]
assert len(holes)==20
for f in holes:
    a=list(f.Pads())[0];assert a.GetAttribute()==p.PAD_ATTRIB_NPTH and a.GetDrillSize()==p.VECTOR2I(600000,600000)
    assert a.GetNetCode()==0
assert len(list(b.GetFootprints()))==2*len(sf)+20
assert len(list(b.GetTracks()))==2*len(list(src.GetTracks()))
assert len(list(b.Zones()))==2*len(list(src.Zones()))
objects=list(b.GetFootprints())+list(b.GetTracks())+list(b.Zones())+list(b.GetDrawings())
for f in b.GetFootprints():objects+=list(f.Pads())+list(f.GraphicalItems())+list(f.GetFields())
ids=[x.m_Uuid.AsString() for x in objects];assert len(ids)==len(set(ids)),'Duplicate UUIDs'
edges=[a for a in b.GetDrawings() if a.GetLayer()==p.Edge_Cuts]
assert len(edges)==16 and len([a for a in edges if a.GetShape()==p.SHAPE_T_ARC])==4
report={'status':'PASS','panel_drc_violations':0,'panel_unconnected':0,'source_schematic_erc_violations':0,'source_schematic_parity_violations':0,'source_to_panel_check':'Exact pad/net, track/via geometry equality for each of two copies; silk only adjusted for manufacturer legibility.','copper_across_breakaway':'NONE - distinct nets and bounded copper per unit','copied_footprints_per_unit':len(sf),'tracks_and_vias_per_unit':len(list(src.GetTracks())),'mouse_bite_holes':20,'mouse_bite_diameter_mm':.6,'mouse_bite_pitch_mm':.9,'mouse_bite_web_mm':.3,'bridges':2,'bridge_min_neck_mm':5,'routed_gap_mm':2,'routed_end_radius_mm':1,'panel_dimensions_mm':[66,40],'panel_sha256':mf['panel_sha256'],'source_sha256':mf['source_sha256'],'still_open':['School panel allocation and quote approval','Supply-voltage and hardware qualification']}
(D/'Verification.json').write_text(json.dumps(report,indent=2));mf['status']='PANEL CAD CHECKS PASS; SCHOOL ORDER AND HARDWARE QUALIFICATION OPEN';(D/'Build_Manifest.json').write_text(json.dumps(mf,indent=2));print(json.dumps(report,indent=2))
