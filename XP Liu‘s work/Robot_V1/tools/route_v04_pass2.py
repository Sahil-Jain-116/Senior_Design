"""Prepare explicit high-current fanouts and continue routing v0.4 only."""

import sys
if "--rebuild-draft" not in sys.argv:
    raise SystemExit("Historical v0.4 construction stage. This can overwrite final CAD. Review inputs and back up manual edits, then explicitly pass --rebuild-draft if intended.")

from pathlib import Path
import pcbnew as k
from build_schematic import psex,sx,one,children,Atom
R=Path(__file__).resolve().parents[1]/'v0.4';TMP=R.parents[1]/'tmp/v04-research'
b=k.LoadBoard(str(TMP/'pass1.kicad_pcb'));mm=k.FromMM
def v(x,y):return k.VECTOR2I(mm(x),mm(y))
fs={f.GetReference():f for f in b.GetFootprints()}
fs['J10'].SetPosition(v(184,133))
tracks=list(b.GetTracks());zones=list(b.Zones())
for t in tracks:
    if t.GetNetname() in ['GND','CP_L_VCP','CP_R_VCP','CP_L_H','CP_L_L','CP_R_H','CP_R_L','USB_CC2','CAM_A_TX_BUS']:
        b.Remove(t)
for z in zones:
    if not z.GetIsRuleArea():b.Remove(z)
def track(net,a,c,w):
    t=k.PCB_TRACK(b);t.SetStart(v(*a));t.SetEnd(v(*c));t.SetWidth(mm(w));t.SetLayer(k.F_Cu);t.SetNet(b.FindNet(net));b.Add(t)
def via(net,x,y):
    t=k.PCB_VIA(b);t.SetPosition(v(x,y));t.SetWidth(mm(.9));t.SetDrill(mm(.4));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet(net));b.Add(t)
for u in ['U2','U3']:
    f=fs[u];cx=k.ToMM(f.GetPosition().x);cy=k.ToMM(f.GetPosition().y)
    for pn,dx,dy in [('8',-5,2.275),('10',6,1.625),('11',4.7,.3)]:
        p=next(p for p in f.Pads() if p.GetNumber()==pn);x=k.ToMM(p.GetPosition().x);y=k.ToMM(p.GetPosition().y)
        nx=cx+dx;ny=cy+dy
        if pn=='11':
            track(p.GetNetname(),(x,y),(cx+4,y),.3)
            track(p.GetNetname(),(cx+4,y),(nx,ny),.3)
        else:track(p.GetNetname(),(x,y),(nx,ny),.3)
        via(p.GetNetname(),nx,ny)
    for dy in [-4.2,4.2]:
        track('GND',(cx,cy),(cx,cy+dy),1.5)
        track('GND',(cx-1,cy+dy),(cx+1,cy+dy),.7)
        for dx in [-1,0,1]:via('GND',cx+dx,cy+dy)
    # The VM bypass and pump capacitor are on the same 6 V node.
for f in fs.values():
    for p in f.Pads():
        if p.GetNetname()=='GND':p.SetLocalZoneConnection(k.ZONE_CONNECTION_THERMAL)
k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
k.ExportSpecctraDSN(b,str(TMP/'v04-pass2.dsn'))
raw=(TMP/'v04-pass2.dsn').read_text().replace('\\','/').replace('(string_quote ")','(string_quote "\\\"")')
d=psex(raw);n=one(d,'network');cl=children(n,'class')[0];names=[x for x in cl[2:] if not isinstance(x,list)];n.remove(cl)
st=one(d,'structure')
st[:]=[a for a in st if not (isinstance(a,list) and a[0]=='keepout')]
power=['BAT_FUSED','BAT_PROTECTED','BAT_SW','VMOTOR_6V','MOTOR_L_OUT1','MOTOR_L_OUT2','MOTOR_R_OUT1','MOTOR_R_OUT2']
usb=[a for a in names if a.startswith('USB_')]
for label,ns,w,clear in [('Power',power,1500,200),('USB',usb,200,160),('Default',[a for a in names if a not in power+usb],250,200)]:
    n.append([Atom('class'),label,*ns,[Atom('circuit'),[Atom('use_via'),'Via[0-3]_700:300_um']],[Atom('rule'),[Atom('width'),Atom(str(w))],[Atom('clearance'),Atom(str(clear))]]])
one(d,'structure').append(psex('(autoroute_settings (fanout off) (autoroute on) (postroute on) (vias on) (layer_rule In1.Cu (active off)))'))
lib=one(d,'library');empty={a[1] for a in children(lib,'padstack') if not children(a,'shape')}
lib[:]=[a for a in lib if not (isinstance(a,list) and a[0]=='padstack' and a[1] in empty)]
for a in children(lib,'image'):a[:]=[z for z in a if not (isinstance(z,list) and z[0]=='pin' and z[1] in empty)]
(TMP/'v04-pass2.dsn').write_text(sx(d).replace('(string_quote "\\\"")','(string_quote ")'))
print('Prepared pass 2')
