"""Rebuild v0.2 from archived v0.1, preserving refs; direct local signal wiring.
Uses KiCad-exported netlist verification after generation. Do not run over hand edits.
"""
from pathlib import Path
import copy, csv, json, math, heapq, collections
from build_schematic import psex,sx,one,children,Atom,uid,q,sym
ROOT=Path(__file__).resolve().parents[1]; SRC=ROOT/'archive/v0.1'
libs={}; specs={}; oldnets={}
for row in csv.DictReader((SRC/'Connections.csv').open(encoding='utf-8-sig')):
    oldnets[(row['Reference'],row['Pin'])]=row['Net']
for f in sorted(SRC.glob('[0-9]*.kicad_sch')):
    a=psex(f.read_text(encoding='utf-8'))
    for l in children(one(a,'lib_symbols'),'symbol'):libs[l[1]]=l
    for s in children(a,'symbol'):
        props={p[1]:p[2] for p in children(s,'property')}; r=props['Reference'];u=int(one(s,'unit')[1])
        specs[(r,u)]={'lib':one(s,'lib_id')[1], 'value':props['Value'], 'fp':props['Footprint'],'dnp':one(s,'dnp')[1]=='yes'}

# Version-independent official N8R8 socket: neither RGB LED GPIO is used.
oldnets.pop(('J7','16')); oldnets[('U6','21')]='MOTOR_R_DIR'
# Board-level camera connector matches Waveshare 13926 P1; PWDN is left un-driven
# because vendor generic schematic includes a possible ground strap on this signal.
for k in list(oldnets):
    if k[0]=='J16' or k[0]=='R21':oldnets.pop(k)
cam=['+3V3_CAM','GND','I2C_SCL','I2C_SDA','CAM_VSYNC','CAM_HREF','CAM_PCLK','CAM_XCLK','CAM_D7','CAM_D6','CAM_D5','CAM_D4','CAM_D3','CAM_D2','CAM_D1','CAM_D0','CAM_RESET_N',None]
oldnets.update({('J16',str(i+1)):n for i,n in enumerate(cam) if n})
specs[('J16',1)].update(lib='Connector_Generic:Conn_02x09_Odd_Even',value='Waveshare 13926 / OV5640-A P1',fp='Connector_PinHeader_2.54mm:PinHeader_2x09_P2.54mm_Vertical')
libs[specs[('J16',1)]['lib']]=sym(specs[('J16',1)]['lib'])
oldnets[('R20','1')]='+3V3_CAM'
# Separate camera supply, so the dual UWB rail does not also carry camera current.
def add(r,lib,value,fp,nets):
    libs[lib]=sym(lib);specs[(r,1)]={'lib':lib,'value':value,'fp':fp,'dnp':False}
    oldnets.update({(r,str(k)):v for k,v in nets.items() if v})
add('U8','Regulator_Linear:AP2112K-3.3','AP2112K-3.3TRG1','Package_TO_SOT_SMD:SOT-23-5',{1:'+5V_SYS',2:'GND',3:'+5V_SYS',5:'+3V3_CAM'})
for r,v,n in [('C27','1u / 10V','+5V_SYS'),('C28','4.7u / 10V','+3V3_CAM')]:add(r,'Device:C',v,'Capacitor_SMD:C_0805_2012Metric',{1:n,2:'GND'})
add('R28','Device:R','10k','Resistor_SMD:R_0805_2012Metric',{1:'MOTOR_R_DIR',2:'GND'})
specs[('U1',1)]['value']='AP2112K-3.3TRG1'
# Exact vendor harness orders. ToF VDD is an output and intentionally not connected.
for r in ['J17','J18']:
    for k in list(oldnets):
        if k[0]==r:oldnets.pop(k)
    side='A' if r=='J17' else 'B'
    nets=[None,'+3V3_PER','GND','I2C_SCL','I2C_SDA','TOF_'+side+'_XSHUT',None]
    oldnets.update({(r,str(i+1)):n for i,n in enumerate(nets) if n})
    specs[(r,1)].update(lib='Connector_Generic:Conn_01x07',value='Pololu 3692 / VDD VIN GND SCL SDA SHUT GPIO',fp='Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical')
    libs['Connector_Generic:Conn_01x07']=sym('Connector_Generic:Conn_01x07')

for ref in ['U2','U3']: specs[(ref,1)]['fp']='Robot_V1:DRV8874_PWP0016J_Thermal'

G=1.27
def mm(v):return round(v*G,4)
def grid(v):return int(round(float(v)/G))
RID=uid('readable-root'); placements={}; sheets=[]; assignments=[]
def pins(lib,unit):
    out=[]
    for sub in children(libs[lib],'symbol'):
        tail=sub[1].rsplit('_',2)
        if len(tail)==3 and int(tail[-2]) in (0,unit):out+=children(sub,'pin')
    return out
class Page:
    def __init__(self,name,title):
        self.name=name;self.title=title;self.id=uid('v02'+name);self.nodes=[];self.libset=set();self.ends=collections.defaultdict(list);self.block=set();self.occ={};self.n=0;self.junctions=set();self.segments=[];self.directions={};sheets.append(self)
    def ident(self):self.n+=1;return uid(self.name+str(self.n))
    def text(self,t,x,y,size=1.8):
        self.nodes.append(f'(text {q(t)} (at {mm(x)} {mm(y)} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{self.ident()}"))')
        # reserve text area from routing
        for yy in range(y-1,y+len(t.splitlines())*3+2):
            for xx in range(x,x+int(max(map(len,t.splitlines()))*.85)+1):self.block.add((xx,yy))
    def wire(self,a,b,net):
        if a==b:return
        assert a[0]==b[0] or a[1]==b[1],(a,b)
        self.segments.append((a,b,net))
        self.nodes.append(f'(wire (pts (xy {mm(a[0])} {mm(a[1])}) (xy {mm(b[0])} {mm(b[1])})) (stroke (width 0) (type default)) (uuid "{self.ident()}"))')
    def place(self,r,x,y,rot=0,unit=1,value=None):
        spec=specs[(r,unit)];lib=spec['lib'];self.libset.add(lib);ps=pins(lib,unit)
        c=round(math.cos(math.radians(rot)));s=round(math.sin(math.radians(rot)))
        pts=[];out=[]
        for pin in ps:
            num=one(pin,'number')[1];at=one(pin,'at');px=grid(at[1]);py=grid(at[2]);pt=(x+c*px-s*py,y-s*px+c*(-py));ang=(int(at[3])+rot)%360
            dx,dy={0:(-1,0),180:(1,0),90:(0,1),270:(0,-1)}[ang];ep=(pt[0]+dx*4,pt[1]+dy*4);net=oldnets.get((r,num));pts.append(pt);self.directions[ep]=(dx,dy)
            if net:
                self.wire(pt,ep,net);self.ends[net].append(ep);assignments.append([self.name,r,num,one(pin,'name')[1],net])
                for i in range(5):self.occ[(pt[0]+dx*i,pt[1]+dy*i)]=(net,0 if dx else 1, i in (0,4))
            else:self.nodes.append(f'(no_connect (at {mm(pt[0])} {mm(pt[1])}) (uuid "{self.ident()}"))')
            out.append((num,pt,ep,net))
        # Bounding pin region: wires can only leave via predefined stubs.
        xmin=min(p[0] for p in pts);xmax=max(p[0] for p in pts);ymin=min(p[1] for p in pts);ymax=max(p[1] for p in pts)
        for xx in range(xmin-1,xmax+2):
            for yy in range(ymin-1,ymax+2):self.block.add((xx,yy))
        ispass=lib.startswith('Device:') and len(ps)==2
        tx=x+5 if ispass and xmin==xmax else x;ty=y-2 if ispass and xmin==xmax else ymin-10
        just='(justify left)' if ispass and xmin==xmax else ''
        val=value or spec['value']; val=val.replace(' OPTIONAL PULLUP',' DNP')
        props=f'(property "Reference" {q(r)} (at {mm(tx)} {mm(ty)} {rot%180}) (effects (font (size 1.5 1.5)) {just})) (property "Value" {q(val)} (at {mm(tx)} {mm(ty+2.5)} {rot%180}) (effects (font (size 1.4 1.4)) {just})) (property "Footprint" {q(spec["fp"])} (at {mm(x)} {mm(y)} 0) (effects (font (size 1 1)) (hide yes)))'
        ins=f'(symbol (lib_id {q(lib)}) (at {mm(x)} {mm(y)} {rot}) (unit {unit}) (in_bom yes) (on_board yes) (dnp {"yes" if spec["dnp"] else "no"}) (uuid "{uid(r+str(unit)+"v02")}") {props}'
        for num,*_ in out:ins+=f'(pin {q(num)} (uuid "{uid(r+num+"pinv02")}"))'
        ins+=f'(instances (project "Robot_V1" (path "/{RID}/{self.id}" (reference {q(r)}) (unit {unit})))))';self.nodes.append(ins)
        for yy in range(int(ty)-1,int(ty)+5):
            for xx in range(int(tx if just else tx-len(val)*.5),int(tx+len(val)*(.95 if just else .5))+1):self.block.add((xx,yy))
        for _,pt,ep,n in out:
            if n:self.block.discard(ep)
        placements[(r,unit)]=(self.name,val,spec)
    def label(self,net,p,global_=True):
        # single global label per routed signal; power labels kept local to parts
        x,y=p
        angle=180 if self.directions.get(p,(0,0))[0]<0 else 0
        self.nodes.append(f'(global_label {q(net)} (shape bidirectional) (at {mm(x)} {mm(y)} {angle}) (effects (font (size 1.27 1.27)) (justify {"right" if angle else "left"})) (uuid "{self.ident()}") (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {mm(x)} {mm(y)} 0) (effects (font (size 1 1)) (hide yes))))')
    def path(self,start,goal,net):
        dirs=[(1,0),(-1,0),(0,1),(0,-1)];queue=[(0,0,start[0],start[1],4)];dist={(start[0],start[1],4):0};prev={};end=None
        while queue:
            _,cost,x,y,d=heapq.heappop(queue);key=(x,y,d)
            if cost!=dist.get(key):continue
            if (x,y)==goal:end=key;break
            here=self.occ.get((x,y))
            for nd,(dx,dy) in enumerate(dirs):
                if here and here[0]!=net and nd!=d:continue
                xx,yy=x+dx,y+dy;p=(xx,yy)
                if not (9<=xx<=317 and 23<=yy<=219):continue
                if p in self.block and p not in (start,goal):continue
                oc=self.occ.get(p);axis=0 if dx else 1
                if oc and oc[0]!=net and (oc[2] or oc[1]==axis):continue
                nc=cost+1+(3 if d!=nd and d!=4 else 0)+(8 if oc and oc[0]!=net else 0)
                k=(xx,yy,nd)
                if nc<dist.get(k,1e20):dist[k]=nc;prev[k]=key;heapq.heappush(queue,(nc+abs(xx-goal[0])+abs(yy-goal[1]),nc,xx,yy,nd))
        if end is None:return None
        path=[]
        while end in prev:path.append(end[:2]);end=prev[end]
        path.append(start);return list(reversed(path))
    def route(self):
        rails={'GND','+5V_SYS','+5V_DEV','+3V3_PER','+3V3_CAM','3V3_DEV','VMOTOR_6V'}
        routed=0
        for net,pts in sorted(self.ends.items(),key=lambda kv:(kv[0] in rails,-len(kv[1]))):
            pts=list(dict.fromkeys(pts))
            if net=='GND':
                for p in pts:self.label(net,p)
                continue
            connected=[pts[0]];remaining=pts[1:];self.label(net,pts[0])
            while remaining:
                _,a,b=min((abs(a[0]-b[0])+abs(a[1]-b[1]),a,b) for a in connected for b in remaining)
                if net in rails and _>65:
                    connected=[b];remaining.remove(b);self.label(net,b);continue
                path=self.path(a,b,net)
                if not path:
                    print('DEBUG',[(z,[( (z[0]+dx,z[1]+dy), (z[0]+dx,z[1]+dy) in self.block, self.occ.get((z[0]+dx,z[1]+dy))) for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]]) for z in [a,b]])
                    raise RuntimeError(f'Cannot route {self.name} {net} {a}->{b}')
                # split at turns; no T endpoint at crossing with another net.
                bends=[path[0]]
                for i in range(1,len(path)-1):
                    if (path[i][0]-path[i-1][0],path[i][1]-path[i-1][1])!=(path[i+1][0]-path[i][0],path[i+1][1]-path[i][1]):bends.append(path[i])
                bends.append(path[-1])
                for u,v in zip(bends,bends[1:]):self.wire(u,v,net)
                for i,p in enumerate(path):
                    nxt=path[min(i+1,len(path)-1)];pr=path[max(i-1,0)];axis=0 if nxt[1]==pr[1] else 1
                    oc=self.occ.get(p)
                    if oc and oc[0]==net and p not in (a,b):self.junctions.add(p)
                    self.occ[p]=(net,axis,p in bends or (oc is not None))
                self.junctions.add(a);self.junctions.add(b);connected.append(b);remaining.remove(b);routed+=1
        # Only place dots on genuine branches of same net, not every point on a straight run.
        for p in self.junctions:
            count=0; crossing_nets=set()
            for a,b,n in self.segments:
                if min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]):
                    count+=1 if p in (a,b) else 2;crossing_nets.add(n)
            if count>=3 and len(crossing_nets)==1:self.nodes.append(f'(junction (at {mm(p[0])} {mm(p[1])}) (diameter 0) (color 0 0 0 0) (uuid "{self.ident()}"))')
        print(self.name,'direct routed branches',routed,flush=True)
    def save(self):
        a=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{uid("file"+self.name)}") (paper "User" 440 340) (title_block (title {q(self.title)}) (date "2026-10-02") (rev "0.2-REVIEW") (comment 1 "Prototype review - not fabrication release")) (lib_symbols '+' '.join(sx(libs[k]) for k in sorted(self.libset))+')\n'+'\n'.join(self.nodes)+' (embedded_fonts no))'
        (ROOT/(self.name+'.kicad_sch')).write_text(a,encoding='utf-8')

def build():
    p=Page('V02_01_Power','01 - Battery protection and logic supplies')
    p.text('BATTERY INPUT / PROTECTION / OFF-BOARD CONVERTERS',12,12,2.3)
    for r,x,y,rot in [('J1',35,47,180),('F1',80,47,90),('D1',135,47,0),('J2',195,47,0),('C1',225,75,0),('C2',260,75,0),('J3',90,104,180),('J4',220,104,180)]:p.place(r,x,y,rot)
    p.text('F970: 8.4V full. F1/holder and converters still require load testing.\nDo not connect F970 directly to the 6V motor or the 5V logic rail.',12,125)
    for r,x,y in [('U1',75,170),('C3',38,170),('C4',116,170),('U8',225,170),('C27',187,170),('C28',266,170)]:p.place(r,x,y)
    p.place('J5',150,198,value='USB: REMOVE SHUNT FIRST')
    for i,r in enumerate(['#FLG1','#FLG2','#FLG3','#FLG4']):p.place(r,34+i*72,210)
    p.text('U1: UWB / ToF / logic rail. U8: camera-only 3.3V.\nEach LDO: provisional <=200mA continuous; verify peak current and temperature.',12,224,1.5)
    p=Page('V02_02_Controller_Camera','02 - Official N8R8 DevKit sockets and removable DVP camera')
    p.text('ESP32-S3 N8R8 / CAMERA / I2C',12,12,2.3)
    p.place('J6',75,65,180,value='DevKit J1 / LEFT 1x22')
    p.place('J7',80,152,180,value='DevKit J3 / RIGHT 1x22')
    p.place('J16',242,75,value='OV5640-A / SKU13926 / P1')
    p.place('R20',275,130,value='10k reset pull-up')
    for r,x,y in [('R1',165,156),('R2',215,156),('R3',155,190),('R4',210,190),('J8',285,185),('#FLG5',272,211),('#FLG6',310,211)]:p.place(r,x,y)
    p.text('Camera P1: exact 2x9 manufacturer pinout; straight-through cable <=10cm.\nPin18 PWDN not driven: vendor diagram includes ground strap. Power off to unplug.\nGPIO38 and GPIO48 unused: official DevKit v1.0/v1.1 LED differences avoided.\nRIGHT DIRECTION now uses SC16IS752 GPIO3; initialize before ARM.',12,224,1.5)
    p=Page('V02_03_Drive_Stop','03 - Dual motor drivers and latched emergency disable')
    p.text('MOTOR POWER STAGES / CURRENT LIMIT / HARDWARE STOP',12,12,2.3)
    for i,(u,x) in enumerate([('U2',78),('U3',231)]):
        p.place(u,x,67)
        for r,dx,y in [(f'C{5+i*5}',39,56),(f'C{6+i*5}',69,47),(f'C{7+i*5}',39,102),(f'C{8+i*5}',69,102),(f'R{5+i*2}',-31,119),(f'C{9+i*5}',9,119),(f'R{6+i*2}',-45,46),(f'J{9+i}',83,78)]:p.place(r,x+dx,y)
    for r,x,y in [('J11',38,167),('R9',82,175),('U4',140,175),('R10',199,175),('C15',236,175),('R28',281,175)]:p.place(r,x,y)
    p.text('Current trip ~1.46A per motor: VREF=1.65V, RIPROPI=2.49k. Test loaded start.\nOpening NC E-stop clears the latch. Closing it does not restart: new ARM edge required.\nDisable = coast. Software timeout/watchdog still required; not an independent watchdog.',12,224,1.5)
    p=Page('V02_04_UWB_ToF','04 - Dual UART bridge, two UWB adapters and ToF shutdown')
    p.text('SC16IS752 / DUAL UWB / TOF',12,12,2.3)
    p.place('U6',87,94)
    for r,x,y in [('Y1',45,37),('C17',16,59),('C18',49,59),('R15',132,40),('C19',172,40),('C20',213,40),('C21',254,40),('J14',175,95),('J15',278,95),('Q1',175,135),('R16',148,153),('Q2',275,135),('R17',245,153),('J17',180,184),('J18',282,184),('Q3',141,198),('Q4',244,198),('R18',106,193),('R19',211,198)]:p.place(r,x,y)
    p.text('UWB = Makerfabs MAUWBM (3.3V UART). Module pin14 TX -> header RX; pin15 RX <- TX.\nModule pin11 reset/wakeup: pull LOW >=3s to reset. Each adapter: 100uF + 100nF locally.\nToF header follows Pololu physical order: VDD(NC), VIN, GND, SCL, SDA, XSHUT, GPIO(NC).\nSC16 GPIO3 drives RIGHT DIR. ToF 0x29; bridge 0x4D; FIFO polling must be validated.',12,224,1.5)
    p=Page('V02_05_Encoder_ADC','05 - Encoder level conversion and analog telemetry')
    p.text('5V ENCODER INPUTS / 3.3V LOGIC / BATTERY AND CURRENT ADC',12,12,2.3)
    p.place('J12',35,48,180,value='ENCODER L / custom harness')
    p.place('J13',35,103,180,value='ENCODER R / custom harness')
    for unit,x,y in [(1,102,45),(2,155,70),(3,102,100),(4,155,125),(5,217,67)]:p.place('U5',x,y,unit=unit)
    for r,x,y in [('R11',67,40),('R12',67,71),('R13',67,99),('R14',67,130),('C16',265,60),('U7',231,163),('R22',43,170),('R23',78,170),('C22',115,170),('R24',43,205),('R25',78,205),('C23',115,205),('C24',284,163),('R26',155,165),('C25',182,177),('D2',180,155),('R27',155,205),('C26',210,205),('D3',180,207)]:p.place(r,x,y)
    p.text('FIT0450 encoder supply=5V. Check actual silkscreen and cable continuity; do not trust colors.\nDNP pullups: fit only after measuring encoder output type. ADS1015=0x48.\nBattery divider 100k/33k measures protected bus. ADC does not implement battery cutoff.',12,224,1.5)
    # Move diagnostic test points beside the circuits they monitor.
    for r,x,y in [('TP1',275,121),('TP2',307,121),('TP3',302,190),('TP4',126,205),('TP6',305,209)]:sheets[0].place(r,x,y)
    sheets[2].place('TP5',280,207)
    for p in sheets:p.route();p.save()
    nodes=[]
    for i,p in enumerate(sheets):
        x=20;y=60+i*35
        nodes.append(f'(sheet (at {x} {y}) (size 220 22) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0)) (uuid "{p.id}") (property "Sheetname" {q(p.title)} (at {x} {y-1.27} 0) (effects (font (size 1.8 1.8)) (justify left bottom))) (property "Sheetfile" {q(p.name+".kicad_sch")} (at {x} {y+23.27} 0) (effects (font (size 1.27 1.27)) (justify left top))) (instances (project "Robot_V1" (path "/{RID}" (page "{i+2}")))))')
    nodes.append(f'(text "ROBOT V1 / v0.2 - CONNECTED FUNCTIONAL SCHEMATICS" (at 20 20 0) (effects (font (size 2.5 2.5)) (justify left top)) (uuid "{uid("v02title")}"))')
    nodes.append(f'(text "Local signal paths are drawn as wires. Global labels are used for rails and page boundaries.\\nReview prototype only: converter selection, UWB adapter layout and physical bring-up remain open." (at 20 34 0) (effects (font (size 1.6 1.6)) (justify left top)) (uuid "{uid("v02note")}"))')
    (ROOT/'Robot_V1.kicad_sch').write_text(f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{RID}") (paper "A3") (lib_symbols) '+'\n'.join(nodes)+' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))',encoding='utf-8')
    with (ROOT/'Connections.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['Sheet','Reference','Pin','PinName','Net']);w.writerows(assignments)
    with (ROOT/'BOM_draft.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['Reference','Value','Footprint','Sheet','Assembly','Notes']);seen=set()
        for (r,u),(page,val,s) in placements.items():
            if r in seen or r.startswith('#'):continue
            seen.add(r);w.writerow([r,val,s['fp'],page,'DNP' if s['dnp'] else 'FIT','Engineering draft; see procurement release list'])
    print('DONE',len(assignments),'connections')
if __name__=='__main__':build()






