"""Audit actual native universal radial capacitor pads and unchanged circuitry."""
from pathlib import Path
import sys,json,hashlib
import pcbnew as k
sys.path.insert(0,str(Path(__file__).parent))
from build_schematic import psex,sx,one,children
R=Path(__file__).resolve().parents[1]/'v0.4';b=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'))
rows=[]
for ref,positive in [('C1','BAT_SW'),('C8','VMOTOR_6V'),('C13','VMOTOR_6V')]:
 f=next(f for f in b.GetFootprints() if f.GetReference()==ref);ps={p.GetNumber():p for p in f.Pads()};a,n=ps['1'],ps['2']
 assert f.GetFPID().GetLibItemName()=='CP_Radial_D8max_P2p5to3p5_Slotted'
 assert a.GetNetname()==positive and n.GetNetname()=='GND'
 assert n.GetDrillShape()==k.PAD_DRILL_SHAPE_OBLONG
 dims=lambda z:[round(k.ToMM(z.x),4),round(k.ToMM(z.y),4)]
 assert dims(a.GetDrillSize())==[.8,.8] and dims(n.GetDrillSize())==[1.8,.8]
 assert dims(n.GetPosition()-a.GetPosition())==[3,0]
 assert dims(n.GetSize())==[2.6,1.6]
 assert not a.IsOnLayer(k.F_Paste) and not n.IsOnLayer(k.F_Paste)
 # Toolpath centreline endpoints correspond to insertion at 2.5 and 3.5mm.
 assert abs(3-(1.8-.8)/2-2.5)<1e-8 and abs(3+(1.8-.8)/2-3.5)<1e-8
 rows.append({'ref':ref,'positive_net':positive,'negative_net':'GND','supported_pitch_mm':[2.5,3.5],'round_hole_mm':.8,'plated_slot_mm':[1.8,.8],'minimum_nominal_annular_ring_mm':.4,'maximum_lead_diameter_mm':.6})
def fps(p):
 return {next(x[2] for x in children(f,'property') if x[1]=='Reference'):sx(f) for f in children(psex(p.read_text()),'footprint')}
old=fps(R.parent/'v0.4_history/Before_CAP_UNIVERSAL/Robot_V1.kicad_pcb');new=fps(R/'Robot_V1.kicad_pcb')
assert set(old)==set(new)
assert {ref for ref in old if old[ref]!=new[ref]}=={'C1','C8','C13'}
report={'result':'PASS','capacitors':rows,'other_footprints_unchanged':len(old)-3,'source':'User confirmed D6mm/P2.5mm/470uF/16V; no exact manufacturer series identified','scope':'Geometry, polarity, solder access and unchanged other footprints; no ESR/ripple/thermal certification','native_pcb_sha256':hashlib.sha256((R/'Robot_V1.kicad_pcb').read_bytes()).hexdigest()}
(R/'review/Capacitor_Fit_Checks.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
