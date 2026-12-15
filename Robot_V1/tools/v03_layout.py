"""Functional-sheet drawing engine, derived from the reviewed v0.2 layout tool.
This module only writes to ROOT when Page.save is called by build_v03.py.
"""
import math, heapq, collections
from build_schematic import uid, q, one, children, sx
ROOT=None
libs={}; specs={}; oldnets={}
G=1.27
def mm(v):return round(v*G,4)
def grid(v):return int(round(float(v)/G))
RID=uid('v03-root'); placements={}; sheets=[]; assignments=[]
def pins(lib,unit):
    out=[]
    for sub in children(libs[lib],'symbol'):
        tail=sub[1].rsplit('_',2)
        if len(tail)==3 and int(tail[-2]) in (0,unit):out+=children(sub,'pin')
    return out
class Page:
    def __init__(self,name,title):
        self.name=name;self.title=title;self.id=uid('v03'+name);self.nodes=[];self.libset=set();self.ends=collections.defaultdict(list);self.block=set();self.occ={};self.n=0;self.junctions=set();self.segments=[];self.directions={};sheets.append(self)
    def ident(self):self.n+=1;return uid(self.name+str(self.n))
    def text(self,t,x,y,size=1.8):
        size=round(size*2,3)
        self.nodes.append(f'(text {q(t)} (at {mm(x)} {mm(y)} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{self.ident()}"))')
        # reserve text area from routing
        for yy in range(y-1,y+len(t.splitlines())*5+2):
            for xx in range(x,x+int(max(map(len,t.splitlines()))*1.65)+1):self.block.add((xx,yy))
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
        bounds=list(pts)
        for sub in children(libs[lib],'symbol'):
            tail=sub[1].rsplit('_',2)
            if len(tail)!=3 or int(tail[-2]) not in (0,unit):continue
            for rect in children(sub,'rectangle'):
                for field in ['start','end']:
                    v=one(rect,field);px=grid(v[1]);py=grid(v[2])
                    bounds.append((x+c*px-s*py,y-s*px-c*py))
        xmin=min(p[0] for p in bounds);xmax=max(p[0] for p in bounds);ymin=min(p[1] for p in bounds);ymax=max(p[1] for p in bounds)
        for xx in range(xmin-1,xmax+2):
            for yy in range(ymin-1,ymax+2):self.block.add((xx,yy))
        ispass=(lib.startswith('Device:') or ':View_Device_' in lib) and len(ps)==2
        tx=x+7 if ispass and xmin==xmax else x;ty=y-2 if ispass and xmin==xmax else ymin-14
        just='(justify left)' if ispass and xmin==xmax else ''
        val=value or spec['value']; val=val.replace(' OPTIONAL PULLUP',' DNP')
        props=f'(property "Reference" {q(r)} (at {mm(tx)} {mm(ty)} {rot%180}) (effects (font (size 3 3)) {just})) (property "Value" {q(val)} (at {mm(tx)} {mm(ty+4)} {rot%180}) (effects (font (size 2.8 2.8)) {just})) (property "Footprint" {q(spec["fp"])} (at {mm(x)} {mm(y)} 0) (effects (font (size 1 1)) (hide yes)))'
        ins=f'(symbol (lib_id {q(lib)}) (at {mm(x)} {mm(y)} {rot}) (unit {unit}) (in_bom yes) (on_board yes) (dnp {"yes" if spec["dnp"] else "no"}) (uuid "{uid(r+str(unit)+"v03")}") {props}'
        for num,*_ in out:ins+=f'(pin {q(num)} (uuid "{uid(r+num+"pinv03")}"))'
        ins+=f'(instances (project "Robot_V1" (path "/{RID}/{self.id}" (reference {q(r)}) (unit {unit})))))';self.nodes.append(ins)
        for yy in range(int(ty)-2,int(ty)+8):
            for xx in range(int(tx if just else tx-max(len(val),len(r))*.9),int(tx+max(len(val),len(r))*(1.8 if just else .9))+1):self.block.add((xx,yy))
        for _,pt,ep,n in out:
            if n:self.block.discard(ep)
        placements[(r,unit)]=(self.name,val,spec)
    def label(self,net,p,global_=True):
        # single global label per routed signal; power labels kept local to parts
        x,y=p
        if net=='GND' and self.directions.get(p,(0,0))[0]==0:
            self.libset.add(GROUND_LIB)
            ref='#PWR'+str(1000*(sheets.index(self)+1)+len([s for s in self.nodes if f'(lib_id {q(GROUND_LIB)})' in s])+1)
            sid=self.ident()
            self.nodes.append(f'(symbol (lib_id {q(GROUND_LIB)}) (at {mm(x)} {mm(y)} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{sid}") (property "Reference" {q(ref)} (at {mm(x)} {mm(y)} 0) (effects (font (size 1 1)) (hide yes))) (property "Value" "GND" (at {mm(x)} {mm(y+6)} 0) (effects (font (size 2.2 2.2)))) (instances (project "Robot_V1" (path "/{RID}/{self.id}" (reference {q(ref)}) (unit 1)))))')
            return
        angle=180 if self.directions.get(p,(0,0))[0]<0 else 0
        self.nodes.append(f'(global_label {q(net)} (shape bidirectional) (at {mm(x)} {mm(y)} {angle}) (effects (font (size 2.2 2.2)) (justify {"right" if angle else "left"})) (uuid "{self.ident()}") (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {mm(x)} {mm(y)} 0) (effects (font (size 1 1)) (hide yes))))')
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
        rails={'GND','+5V_SYS','+5V_DEV','+3V3_PER','+3V3_CAM','3V3_DEV','VMOTOR_6V','+3V3_MCU','+5V_CAM','+5V_CAM_B','USB_VBUS'}
        routed=0
        for net,pts in sorted(self.ends.items(),key=lambda kv:(kv[0] in rails,-len(kv[1]))):
            pts=list(dict.fromkeys(pts))
            if net=='GND':
                for p in pts:self.label(net,p)
                continue
            if net in getattr(self,'split_nets',set()):
                self.label(net,pts.pop(0))
                if not pts:continue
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
        # Merge overlapping collinear runs. Count distinct directions, not repeated
        # segments, so a reused trunk does not acquire a row of false junction dots.
        runs=collections.defaultdict(list)
        for a,b,n in self.segments:
            axis=0 if a[1]==b[1] else 1
            runs[(n,axis,a[1-axis])].append(sorted([a[axis],b[axis]]))
        self.nodes=[s for s in self.nodes if not s.startswith('(wire ')]
        self.segments=[]
        for (n,axis,fixed),intervals in runs.items():
            merged=[]
            for lo,hi in sorted(intervals):
                if merged and lo<=merged[-1][1]:merged[-1][1]=max(hi,merged[-1][1])
                else:merged.append([lo,hi])
            for lo,hi in merged:
                a=(lo,fixed) if axis==0 else (fixed,lo)
                b=(hi,fixed) if axis==0 else (fixed,hi)
                self.wire(a,b,n)
        for p in self.junctions:
            directions=set();crossing_nets=set()
            for a,b,n in self.segments:
                if min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]):
                    crossing_nets.add(n)
                    for endpoint in (a,b):
                        if endpoint!=p:directions.add(((endpoint[0]>p[0])-(endpoint[0]<p[0]),(endpoint[1]>p[1])-(endpoint[1]<p[1])))
            if len(directions)>=3 and len(crossing_nets)==1:self.nodes.append(f'(junction (at {mm(p[0])} {mm(p[1])}) (diameter 0) (color 0 0 0 0) (uuid "{self.ident()}"))')
        print(self.name,'direct routed branches',routed,flush=True)
    def save(self):
        a=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{uid("file"+self.name)}") (paper "User" 440 340) (title_block (title {q(self.title)}) (date "2026-10-08") (rev "0.3-DRAFT") (comment 1 "Prototype review - not fabrication release")) (lib_symbols '+' '.join(sx(libs[k]) for k in sorted(self.libset))+')\n'+'\n'.join(self.nodes)+' (embedded_fonts no))'
        (ROOT/(self.name+'.kicad_sch')).write_text(a,encoding='utf-8')
