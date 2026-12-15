"""Export a constrained routing job for the reviewed PAD-FIT2 changes.

Preserves current native geometry and planes. Explicit --prepare/--import only.
"""
from pathlib import Path
import sys,json
import pcbnew as k
from build_schematic import psex,sx,one,children,Atom
R=Path(__file__).resolve().parents[1]/'v0.4';T=R.parents[1]/'tmp/v04-research'
b=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'))
if '--prepare' in sys.argv:
    # Remove old copper colliding with newly placed THROUGH-HOLE sensor pads on
    # any copper layer, not only the front copper layer.
    refs={'J14','J15','J17','J18','J20','PS1','PS2'}
    pads=[p for f in b.GetFootprints() if f.GetReference() in refs for p in f.Pads()]
    removed=[]
    for t in list(b.GetTracks()):
        layer=t.GetLayer();via=isinstance(t,k.PCB_VIA)
        if any((via or p.IsOnLayer(layer)) and p.GetNetname()!=t.GetNetname() and t.GetEffectiveShape(layer).Collide(p.GetEffectiveShape(layer),k.FromMM(.21)) for p in pads):
            b.Remove(t);t.thisown=True;removed.append(t)
    for z in b.Zones():z.UnFill()
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
    k.ExportSpecctraDSN(b,str(T/'padfit.dsn'))
    raw=(T/'padfit.dsn').read_text().replace('\\','/').replace('(string_quote ")','(string_quote "\\\"")')
    d=psex(raw);n=one(d,'network');cl=children(n,'class')[0];names=[x for x in cl[2:] if not isinstance(x,list)]
    n[:]=[x for x in n if not (isinstance(x,list) and x[0]=='class')]
    power=['BAT_FUSED','BAT_PROTECTED','BAT_SW','VMOTOR_6V','MOTOR_L_OUT1','MOTOR_L_OUT2','MOTOR_R_OUT1','MOTOR_R_OUT2','+5V_SYS']
    usb=[a for a in names if a.startswith('USB_')]
    for label,ns,w,c in [('Power',power,1200,200),('USB',usb,200,160),('Default',[a for a in names if a not in power+usb],250,200)]:
        n.append([Atom('class'),label,*ns,[Atom('circuit'),[Atom('use_via'),'Via[0-3]_700:300_um']],[Atom('rule'),[Atom('width'),Atom(str(w))],[Atom('clearance'),Atom(str(c))]]])
    st=one(d,'structure')
    # This router version silently stops parsing this KiCad export when planes
    # are present. Strip planes/keepouts from the ROUTER COPY ONLY. Native zones
    # remain intact; local finishing must resolve every keepout violation and
    # restore plane connectivity, followed by the full native DRC.
    st[:]=[x for x in st if not(isinstance(x,list) and x[0] in ['plane','keepout'])]
    st.append(psex('(autoroute_settings (fanout off) (autoroute on) (postroute off) (vias on) (layer_rule In1.Cu (active off)))'))
    lib=one(d,'library');empty={a[1] for a in children(lib,'padstack') if not children(a,'shape')}
    lib[:]=[a for a in lib if not (isinstance(a,list) and a[0]=='padstack' and a[1] in empty)]
    for a in children(lib,'image'):a[:]=[z for z in a if not (isinstance(z,list) and z[0]=='pin' and z[1] in empty)]
    (T/'padfit.dsn').write_text(sx(d).replace('(string_quote "\\\"")','(string_quote ")'))
    print('Prepared fixed-existing-route job; removed',len(removed),'colliding tracks.')
elif '--import' in sys.argv:
    assert k.ImportSpecctraSES(b,str(T/'padfit.ses'))
    for t in b.GetTracks():t.SetLocked(False)
    for z in b.Zones():z.UnFill()
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
    print('Imported mechanical revision routes, retained original planes.')
else:raise SystemExit('Use --prepare or --import after reviewing the routing job.')
