"""Read-only native audit of the SBM1040 footprint, polarity and solder access."""
from pathlib import Path
import sys,json,hashlib,csv,math
import pcbnew as k
R=Path(__file__).resolve().parents[1]/'v0.4'
b=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'));d=next(f for f in b.GetFootprints() if f.GetReference()=='D1')
ps={p.GetNumber():p for p in d.Pads() if p.GetNumber()}
assert d.GetValue()=='SBM1040-13-F' and d.GetFPID().GetLibItemName()=='D_SBM1040_POWERMITE3'
assert set(ps)=={'1','2','3'}
assert {i:p.GetNetname() for i,p in ps.items()}=={'1':'BAT_FUSED','2':'BAT_FUSED','3':'BAT_PROTECTED'}
assert tuple(round(k.ToMM(x),3) for x in (ps['3'].GetSize().x,ps['3'].GetSize().y))==(4.83,5.33)
assert abs(k.ToMM((ps['1'].GetPosition()-ps['2'].GetPosition()).EuclideanNorm())-1.83)<.001
assert not ps['3'].IsOnLayer(k.F_Paste)
paste=[p for p in d.Pads() if not p.GetNumber() and p.IsOnLayer(k.F_Paste)]
assert len(paste)==4
coverage=sum(k.ToMM(p.GetSize().x)*k.ToMM(p.GetSize().y) for p in paste)/(4.83*5.33)
assert .65<coverage<.7
for t in b.GetTracks():
 if isinstance(t,k.PCB_VIA):
  for p in ps.values():assert not p.GetEffectiveShape(k.F_Cu).Collide(k.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2),k.FromMM(.1))
thermal={net:sum(isinstance(t,k.PCB_VIA) and t.GetNetname()==net for t in b.GetTracks()) for net in ['BAT_FUSED','BAT_PROTECTED']}
assert thermal=={'BAT_FUSED':11,'BAT_PROTECTED':21}
# Compare complete serialized footprint geometry with the previous snapshot,
# avoiding a second pcbnew LoadBoard in the same process.
sys.path.insert(0,str(Path(__file__).parent))
from build_schematic import psex,children,one,sx
def selected(path):
 a=psex(path.read_text());return {next(p[2] for p in children(f,'property') if p[1]=='Reference'):sx(f) for f in children(a,'footprint')}
before=selected(R.parent/'v0.4_history/Before_SBM1040/Robot_V1.kicad_pcb');after=selected(R/'Robot_V1.kicad_pcb')
unchanged=['J21','U9','SW1','SW2','PS1','PS2','JP4','J24']
assert all(before[x]==after[x] for x in unchanged)
inv=list(csv.DictReader((R/'Inventory_Reconciliation.csv').open(encoding='utf-8-sig')))
assert next(x for x in inv if x['MPN']=='SSC54-E3/57T')['Used_default_three']=='0'
report={'result':'PASS','part':'SBM1040-13-F','polarity':{i:p.GetNetname() for i,p in ps.items()},'anode_pitch_mm':1.83,'cathode_land_mm':[4.83,5.33],'anode_lands_mm':[1.1,1.1],'cathode_paste_windows':4,'cathode_paste_coverage_percent':coverage*100,'battery_thermal_vias':thermal,'unchanged_footprints':unchanged,'native_pcb_sha256':hashlib.sha256((R/'Robot_V1.kicad_pcb').read_bytes()).hexdigest(),'thermal_scope':'Layout/nominal-rating checks only; no solved thermal model or measured board current rating','conservative_current_A':5.31,'loss_allowance_W':5.31*.51,'theta_JA_target_C_per_W_at_40C_ambient_125C_junction':(125-40)/(5.31*.51)}
(R/'review/Diode_Checks.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
