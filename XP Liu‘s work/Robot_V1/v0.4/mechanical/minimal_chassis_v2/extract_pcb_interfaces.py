"""Read actual v0.4 KiCad footprints and pad nets; never modify the board."""
import pcbnew,json,hashlib
from pathlib import Path
OUT=Path(__file__).parent;PCB=OUT.parent.parent/'Robot_V1.kicad_pcb'
b=pcbnew.LoadBoard(str(PCB));mm=pcbnew.ToMM
def xy(v):return [mm(v.x),mm(v.y)]
def bounds(bb):return {'min':[mm(bb.GetX()),mm(bb.GetY())],'max':[mm(bb.GetRight()),mm(bb.GetBottom())]}
records=[]
for fp in b.GetFootprints():
    ref=fp.GetReference();bb=fp.GetBoundingBox(False,False)
    rec={'ref':ref,'value':fp.GetValue(),'footprint':fp.GetFPID().GetLibItemName(),'position_mm':xy(fp.GetPosition()),'rotation_deg':fp.GetOrientationDegrees(),'layer':b.GetLayerName(fp.GetLayer()),'DNP':fp.IsDNP(),'bounds_mm':bounds(bb),'pads':[{'number':pad.GetNumber(),'xy_mm':xy(pad.GetPosition()),'net':pad.GetNetname(),'size_mm':xy(pad.GetSize())}for pad in fp.Pads()]}
    courtyards=[]
    for item in fp.GraphicalItems():
        if item.GetLayer()in[pcbnew.F_CrtYd,pcbnew.B_CrtYd]:
            courtyards.append({'layer':b.GetLayerName(item.GetLayer()),'bounds_mm':bounds(item.GetBoundingBox())})
    rec['courtyard_segments']=courtyards
    rec['models']=[{'path':m.m_Filename,'offset':[m.m_Offset.x,m.m_Offset.y,m.m_Offset.z],'rotation':[m.m_Rotation.x,m.m_Rotation.y,m.m_Rotation.z]}for m in fp.Models()]
    records.append(rec)
report={'source':str(PCB),'sha256':hashlib.sha256(PCB.read_bytes()).hexdigest(),'edge_bounds_mm':bounds(b.GetBoardEdgesBoundingBox()),'footprints':sorted(records,key=lambda x:x['ref'])}
(OUT/'pcb_actual_interfaces.json').write_text(json.dumps(report,indent=2,default=str))
for x in report['footprints']:
    if x['ref'].startswith(('J','SW','PS','H'))or x['ref']=='U3':
        print(x['ref'],x['value'],'at',x['position_mm'],'rot',x['rotation_deg'],'layer',x['layer'],'DNP',x['DNP'],'bbox',x['bounds_mm'],'fp',x['footprint'])
print('BOARD',report['edge_bounds_mm'])
