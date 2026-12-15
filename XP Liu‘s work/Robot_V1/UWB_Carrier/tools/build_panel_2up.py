"""Build an isolated two-copy fabrication panel without changing the source carrier."""
from pathlib import Path
import json,hashlib
import pcbnew as p
R=Path(__file__).resolve().parents[1];OUT=R/'panel_2up';OUT.mkdir(exist_ok=True)
SOURCE=R/'UWB_Carrier.kicad_pcb';DEST=OUT/'UWB_Carrier_2up.kicad_pcb';MAN=OUT/'Build_Manifest.json'
source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
assert source_hash==json.loads((R/'review/Release_Review.json').read_text())['pcb_sha256']
if DEST.exists():
    assert MAN.exists() and json.loads(MAN.read_text())['panel_sha256']==hashlib.sha256(DEST.read_bytes()).hexdigest(),'Manual panel edits detected'
src=p.LoadBoard(str(SOURCE));b=p.BOARD();b.SetCopperLayerCount(2)
def v(x,y):return p.VECTOR2I(round(x*1e6),round(y*1e6))
settings=b.GetDesignSettings();settings.SetBoardThickness(p.FromMM(1.6));settings.m_MinClearance=p.FromMM(.2)
settings.m_CopperEdgeClearance=p.FromMM(.5);settings.m_TrackMinWidth=p.FromMM(.25);settings.m_MinThroughDrill=p.FromMM(.3)
settings.m_HoleToHoleMin=p.FromMM(.25);settings.m_MinSilkTextHeight=p.FromMM(1);settings.m_MinSilkTextThickness=p.FromMM(.15)
tb=b.GetTitleBlock();tb.SetTitle('MAUWBM two-up breakaway panel');tb.SetRevision('0.3-2UP');tb.SetDate('2026-10-29');tb.SetComment(0,'66 x 40 mm / TWO IDENTICAL 32 x 40 mm CARRIERS');b.SetTitleBlock(tb)
def text(label,pt,layer=p.F_SilkS,size=1):
    t=p.PCB_TEXT(b);t.SetText(label);t.SetPosition(pt);t.SetLayer(layer);t.SetTextSize(v(size,size));t.SetTextThickness(p.FromMM(.15));b.Add(t);return t
copy_manifest=[]
for letter,dx in [('A',0),('B',34)]:
    shift=v(dx,0);nets={}
    for n in src.GetNetsByNetcode().values():
        if n.GetNetCode():
            nn=p.NETINFO_ITEM(b,'/'+letter+'/'+n.GetNetname().lstrip('/'));b.Add(nn);nets[n.GetNetCode()]=nn
    for f in src.GetFootprints():
        nf=p.Cast_to_FOOTPRINT(f.Duplicate(False));nf.SetParent(b);nf.SetReference(letter+'_'+f.GetReference());nf.SetBoardOnly(True);nf.Move(shift)
        for pad,sp in zip(nf.Pads(),f.Pads()):
            if sp.GetNetCode():pad.SetNet(nets[sp.GetNetCode()])
        original=f.Reference();nf.Reference().SetVisible(False)
        if original.IsVisible() and original.GetLayer() in (p.F_SilkS,p.B_SilkS):
            t=text(f.GetReference(),original.GetPosition()+shift,original.GetLayer())
            t.SetTextAngle(original.GetTextAngle());t.SetMirrored(original.IsMirrored())
        # Manufacturer legend stroke minimum; copper/pads are unchanged.
        for g in nf.GraphicalItems():
            if isinstance(g,p.PCB_SHAPE) and g.GetLayer() in (p.F_SilkS,p.B_SilkS) and g.GetWidth()<p.FromMM(.15):g.SetWidth(p.FromMM(.15))
        b.Add(nf)
    for item in src.GetTracks():
        n=(p.Cast_to_PCB_VIA if isinstance(item,p.PCB_VIA) else p.Cast_to_PCB_TRACK)(item.Duplicate());n.SetParent(b);n.Move(shift)
        if item.GetNetCode():n.SetNet(nets[item.GetNetCode()])
        b.Add(n)
    for item in src.Zones():
        n=p.Cast_to_ZONE(item.Duplicate(False));n.SetParent(b);n.Move(shift)
        if item.GetNetCode():n.SetNet(nets[item.GetNetCode()])
        b.Add(n)
    for item in src.GetDrawings():
        if item.GetLayer() not in (p.F_SilkS,p.B_SilkS):continue
        n=(p.Cast_to_PCB_TEXT if isinstance(item,p.PCB_TEXT) else p.Cast_to_PCB_SHAPE)(item.Duplicate());n.SetParent(b);n.Move(shift)
        if isinstance(n,p.PCB_TEXT):
            n.SetTextSize(v(1,1));n.SetTextThickness(p.FromMM(.15))
            if n.GetText()=='UWB 3V3 ONLY':n.SetPosition(v(66+dx,88.4))
        b.Add(n)
    copy_manifest.append({'copy':letter,'offset_mm':[dx,0],'reference_prefix':letter+'_','net_prefix':'/'+letter+'/'})

# Absolute CAD origin (50,50). Rounded 2 mm wide routed slots; two 5 mm necks.
def pos(a):return v(a[0]+50,a[1]+50)
def line(a,c):
    s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(pos(a));s.SetEnd(pos(c));s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));b.Add(s)
def arc(a,mid,c):
    s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_ARC);s.SetArcGeometry(pos(a),pos(mid),pos(c));s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));b.Add(s)
for a,c in [((0,0),(32,0)),((32,0),(32,6)),((34,6),(34,0)),((34,0),(66,0)),((66,0),(66,40)),((66,40),(34,40)),((34,40),(34,26)),((32,26),(32,40)),((32,40),(0,40)),((0,40),(0,0)),((32,13),(32,19)),((34,19),(34,13))]:line(a,c)
arc((32,6),(33,7),(34,6));arc((34,26),(33,25),(32,26))
arc((32,19),(33,20),(34,19));arc((34,13),(33,12),(32,13))

# Five 0.6 mm NPTH holes per fracture row, 0.9 mm pitch / 0.3 mm web.
# Two rows per bridge, two bridges. No electrical connection crosses the gap.
lib=p.FOOTPRINT(None);lib.SetFPID(p.LIB_ID('UWB_Carrier','MouseBite_0p6'));lib.SetBoardOnly(True)
lib.Reference().SetVisible(False);lib.Value().SetVisible(False)
pa=p.PAD(lib);pa.SetNumber('');pa.SetAttribute(p.PAD_ATTRIB_NPTH);pa.SetShape(p.PAD_SHAPE_CIRCLE);pa.SetSize(v(.6,.6));pa.SetDrillSize(v(.6,.6));pa.SetLayerSet(p.LSET.AllCuMask());lib.Add(pa)
p.FootprintSave(str(R/'UWB_Carrier.pretty'),lib)
holes=[]
for top in [7,20]:
    for x in [32,34]:
        for i in range(5):
            y=top+.7+i*.9
            f=p.FootprintLoad(str(R/'UWB_Carrier.pretty'),'MouseBite_0p6');f.SetPosition(pos((x,y)));f.SetReference('MB'+str(len(holes)+1));f.Reference().SetVisible(False);f.Value().SetVisible(False);f.SetBoardOnly(True);b.Add(f);holes.append([x,y])
text('TWO-UP MOUSE-BITE PANEL / 66 x 40 mm',v(83,44),p.Dwgs_User,1.3)
text('5 PANELS = 10 CARRIERS / SEPARATE BEFORE SOLDERING',v(83,94),p.Dwgs_User,1.1)
text('2 mm routing; TWO 5 mm necks; 20 x 0.6 mm NPTH break holes',v(83,97),p.Dwgs_User,1)
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(DEST),b)
project={'meta':{'filename':'UWB_Carrier_2up.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.2,'min_copper_edge_clearance':.5,'min_track_width':.25,'min_through_hole_diameter':.3,'min_hole_to_hole':.25,'min_silk_text_height':1.0,'min_silk_text_thickness':.15}}}}
(OUT/'UWB_Carrier_2up.kicad_pro').write_text(json.dumps(project,indent=2))
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "UWB_Carrier") (type "KiCad") (uri "${KIPRJMOD}/../UWB_Carrier.pretty") (options "") (descr "Carrier local footprints")))')
manifest={'source_sha256':source_hash,'panel_sha256':hashlib.sha256(DEST.read_bytes()).hexdigest(),'panel_size_mm':[66,40],'unit_size_mm':[32,40],'copies':copy_manifest,'bridges':2,'neck_width_mm':5,'routing_gap_mm':2,'mouse_bite_diameter_mm':.6,'mouse_bite_pitch_mm':.9,'mouse_bite_holes':holes,'status':'BUILT - PANEL CHECKS PENDING'}
MAN.write_text(json.dumps(manifest,indent=2));print(json.dumps({k:v for k,v in manifest.items() if k!='mouse_bite_holes'},indent=2))

