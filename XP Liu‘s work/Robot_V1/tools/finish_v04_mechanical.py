"""Finish PAD-FIT2 local routes, remove abandoned stubs and place clear silk.

Explicit stages; requires review of the specified DRC input before use.
"""
from pathlib import Path
import sys,json
import pcbnew as k
from v04_geometry import Geometry,add_path,v,mm
R=Path(__file__).resolve().parents[1]/'v0.4';T=R.parents[1]/'tmp/v04-research'
b=k.LoadBoard(str(R/'Robot_V1.kicad_pcb'));removed=[]
def via(net,x,y):
    t=k.PCB_VIA(b);t.SetPosition(v(x,y));t.SetWidth(mm(.9));t.SetDrill(mm(.4));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet(net));t.SetIsFree(True);b.Add(t)
def connect(net,a,c,layer,width=.25,radius=20):
    pts=Geometry(b,net,layer,width).search(v(*a),v(*c),radius=radius);add_path(b,net,pts,width,layer);print('Connected',net,flush=True)
if '--local' in sys.argv:
    j=json.loads((T/'padfit-routed-drc.json').read_text(encoding='utf-8'))
    ids={i['uuid'] for x in j['violations'] if x['type']=='items_not_allowed' for i in x['items']}
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in ids:b.Remove(t);t.thisown=True;removed.append(t)
    for z in b.Zones():z.UnFill()
    # Output-current fanout sits outside the module and never uses via-in-pad.
    add_path(b,'+3V3',[v(139.05,156.2),v(143.5,156.2)],1.2)
    via('+3V3',142.5,156.2);via('+3V3',143.5,156.2)
    # Bridge the two local signal gaps created by the debug-header move.
    tracks={t.m_Uuid.AsString():t for t in b.GetTracks()}
    for net in ['TOF_B_SHUT_CTL','FAULT_R_N']:
        x=next(x for x in j['unconnected_items'] if net in x['items'][0]['description'])
        aa,cc=[tracks[i['uuid']] for i in x['items']]
        a,c=min(((a,c) for a in [aa.GetStart(),aa.GetEnd()] for c in [cc.GetStart(),cc.GetEnd()]),key=lambda x:(x[0]-x[1]).EuclideanNorm())
        if net=='FAULT_R_N':
            ends=[]
            for p in [v(130,76.8632),v(141.015,79)]:
                print('Escaping',k.ToMM(p.x),k.ToMM(p.y),flush=True)
                pts=Geometry(b,net,k.F_Cu,.2).search(p,radius=8);add_path(b,net,pts,.2)
                t=k.PCB_VIA(b);t.SetPosition(pts[-1]);t.SetWidth(mm(.7));t.SetDrill(mm(.3));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetNet(b.FindNet(net));b.Add(t);ends.append(pts[-1])
            a,c=ends;connect(net,(k.ToMM(a.x),k.ToMM(a.y)),(k.ToMM(c.x),k.ToMM(c.y)),k.B_Cu)
        else:connect(net,(k.ToMM(a.x),k.ToMM(a.y)),(k.ToMM(c.x),k.ToMM(c.y)),aa.GetLayer())
elif '--power' in sys.argv:
    # Direct-solder module inputs need new surface fanouts; the old PTH module
    # pads were also the layer transitions for these branches.
    for z in b.Zones():z.UnFill()
    for t in list(b.GetTracks()):
        if t.GetNetname()=='BAT_SW' and t.GetLayer()==k.F_Cu and min(t.GetStart().x,t.GetEnd().x)>mm(150):
            b.Remove(t);removed.append(t)
    add_path(b,'BAT_SW',[v(118.95,156.2),v(114.2,156.2)],1.2)
    for x in [114.2,115.2]:via('BAT_SW',x,156.2)
    g=Geometry(b,'BAT_SW',k.F_Cu,1.2);original=g.via_ok
    g.via_ok=lambda x,y:original(x,y) and g.clear(k.SHAPE_CIRCLE(v(x,y),mm(.45)),x,y,True) and (x<152.5 or y<141.1)
    pts=g.search(v(154.85,143.7),radius=10);add_path(b,'BAT_SW',pts,1.2)
    end=pts[-1];ex,ey=k.ToMM(end.x),k.ToMM(end.y);via('BAT_SW',ex,ey);print('PS2 input escape',ex,ey,flush=True)
    connect('BAT_SW',(114.2,156.2),(ex,ey),k.B_Cu,1.2,65)
    # The battery ADC input draws microamps and uses a separate signal-width
    # spur to C2's BAT_SW pad, never a power-current path through the divider.
    connect('BAT_SW',(73.8418,96.3982),(87.4375,141),k.B_Cu,.25,60)
    via('BAT_SW',87.4375,138.5)
    connect('BAT_SW',(87.4375,138.5),(87.4375,141),k.F_Cu,.7)
    connect('BAT_SW',(87.4375,138.5),(87.4375,141),k.B_Cu,.25)
elif '--chain' in sys.argv:
    # Walk abandoned degree-one traces in memory rather than invoking DRC once
    # for every 0.1mm segment of a legacy routed curve. Preserve pad/via/branch
    # attachments and same-net filled copper.
    j=json.loads((T/'padfit-current-drc.json').read_text(encoding='utf-8'))
    ids={i['uuid'] for x in j['violations'] if x['type']=='track_dangling' for i in x['items']}
    alltracks=list(b.GetTracks());alive={t.m_Uuid.AsString():t for t in alltracks};pads=[p for f in b.GetFootprints() for p in f.Pads()]
    def touches(p,t):
        a=t.GetStart();c=t.GetEnd();dx=c.x-a.x;dy=c.y-a.y;ll=dx*dx+dy*dy
        if not ll:return (p-a).EuclideanNorm()<mm(.001)
        q=max(0,min(1,((p.x-a.x)*dx+(p.y-a.y)*dy)/ll))
        return (p.x-a.x-q*dx)**2+(p.y-a.y-q*dy)**2<mm(.001)**2
    queue=list(ids)
    while queue:
        uid=queue.pop();t=alive.get(uid)
        if t is None or isinstance(t,k.PCB_VIA):continue
        net=t.GetNetname();layer=t.GetLayer();neigh=[];free=False
        for p in [t.GetStart(),t.GetEnd()]:
            touching=[o for key,o in alive.items() if key!=uid and o.GetNetname()==net and o.IsOnLayer(layer) and touches(p,o)]
            protected=any(o.GetNetname()==net and o.IsOnLayer(layer) and o.GetEffectiveShape(layer).Collide(k.SHAPE_CIRCLE(p,1)) for o in pads)
            protected|=any(not z.GetIsRuleArea() and z.GetNetname()==net and z.GetLayer()==layer and z.GetFilledPolysList(layer).Contains(p) for z in b.Zones())
            if not touching and not protected:free=True
            neigh.extend(touching)
        if free:
            b.Remove(t);removed.append(t);del alive[uid];queue.extend(o.m_Uuid.AsString() for o in neigh)
    print('Pruned abandoned trace chains:',len(removed))
elif '--prune' in sys.argv:
    j=json.loads((T/'padfit-current-drc.json').read_text(encoding='utf-8'))
    ids={i['uuid'] for x in j['violations'] if x['type'] in ['track_dangling','via_dangling'] for i in x['items']}
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in ids:b.Remove(t);t.thisown=True;removed.append(t)
    print('Removed abandoned stubs:',len(removed))
elif '--silk' in sys.argv:
    def box(o,pad=0):
        a=o.GetBoundingBox();return [k.ToMM(a.GetLeft())-pad,k.ToMM(a.GetTop())-pad,k.ToMM(a.GetRight())+pad,k.ToMM(a.GetBottom())+pad]
    def overlap(a,c):return a[0]<c[2] and a[2]>c[0] and a[1]<c[3] and a[3]>c[1]
    obs=[];fps=list(b.GetFootprints())
    for f in fps:
        cy=[box(g,.12) for g in f.GraphicalItems() if g.GetLayer()==k.F_CrtYd]
        if f.GetReference()=='U9':obs.extend([[72.1,50.1,91.9,70.6],[57.8,29.1,106.2,50.4]])
        elif cy:obs.append([min(a[0] for a in cy),min(a[1] for a in cy),max(a[2] for a in cy),max(a[3] for a in cy)])
        for g in f.GraphicalItems():
            if g.GetLayer()==k.F_SilkS:obs.append(box(g,.15))
        obs.extend(box(p,.22) for p in f.Pads())
    def place(t,cx,cy,rad):
        opts=[(i*.5,j*.5) for i in range(-rad,rad+1) for j in range(-rad,rad+1)];opts.sort(key=lambda a:a[0]**2+a[1]**2+.2*abs(a[0]))
        for dx,dy in opts:
            t.SetPosition(v(cx+dx,cy+dy));bb=box(t,.13)
            if bb[0]<50.7 or bb[1]<50.7 or bb[2]>189.3 or bb[3]>169.3:continue
            if not any(overlap(bb,o) for o in obs):obs.append(bb);return
        raise RuntimeError('No silk space: '+t.GetText())
    for d in b.GetDrawings():
        if isinstance(d,k.PCB_TEXT) and d.GetLayer()==k.F_SilkS:
            p=d.GetPosition();place(d,k.ToMM(p.x),k.ToMM(p.y),30)
    for f in sorted(fps,key=lambda f:(not f.GetReference().startswith(('U','J')),f.GetReference())):
        t=f.Reference()
        if not t.IsVisible():continue
        t.SetTextSize(v(.85,.85));t.SetTextThickness(mm(.13));t.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T));p=f.GetPosition();place(t,k.ToMM(p.x),k.ToMM(p.y),35)
else:raise SystemExit('Choose --local, --prune or --silk.')
for z in b.Zones():z.UnFill()
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(R/'Robot_V1.kicad_pcb'),b)
