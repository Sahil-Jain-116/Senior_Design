"""Native KiCad geometry clearance queries and short local route search."""
import math,heapq,itertools
import pcbnew as k
mm=k.FromMM
def v(x,y):return k.VECTOR2I(mm(x),mm(y))
class Geometry:
    def __init__(self,b,net,layer=k.F_Cu,width=.25):
        self.net=net;self.layer=layer;self.width=width;self.bins={};self.holes={}
        self.items=list(b.GetTracks())+[p for f in b.GetFootprints() for p in f.Pads()]
        for o in self.items:
            if o.GetNetname()==net:continue
            ly=o.GetLayer() if isinstance(o,k.PCB_TRACK) and not isinstance(o,k.PCB_VIA) else k.F_Cu
            sh=o.GetEffectiveShape(ly);bb=o.GetBoundingBox();x1,y1,x2,y2=[k.ToMM(t) for t in [bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()]]
            for x in range(math.floor((x1-1)/2),math.floor((x2+1)/2)+1):
                for y in range(math.floor((y1-1)/2),math.floor((y2+1)/2)+1):self.bins.setdefault((x,y),[]).append((o,sh))
        self.pads=[p for f in b.GetFootprints() for p in f.Pads()]
    def clear(self,shape,x,y,all_layers=False):
        for o,sh in self.bins.get((math.floor(x/2),math.floor(y/2)),[]):
            if not all_layers and not o.IsOnLayer(self.layer):continue
            if sh.Collide(shape,mm(.205)):return False
        return True
    def via_ok(self,x,y):
        if not (51<x<189 and 51<y<169):return False
        c=v(x,y)
        if not self.clear(k.SHAPE_CIRCLE(c,mm(.35)),x,y,True):return False
        h=k.SHAPE_CIRCLE(c,mm(.15))
        return not any(p.GetEffectiveShape(k.F_Cu).Collide(h,mm(.2)) for p in self.pads)
    def search(self,start,end=None,radius=10):
        sx,sy=k.ToMM(start.x),k.ToMM(start.y);goal=None if end is None else (k.ToMM(end.x),k.ToMM(end.y))
        step=.1;serial=itertools.count();queue=[(0,next(serial),(0,0))];cost={(0,0):0};prev={};cache={}
        while queue:
            _,_,q=heapq.heappop(queue);x,y=sx+q[0]*step,sy+q[1]*step
            if goal:
                gx,gy=goal;done=math.hypot(x-gx,y-gy)<.31 and self.clear(k.SHAPE_SEGMENT(v(x,y),end,mm(self.width)),x,y)
            else:done=cost[q]>.6 and self.via_ok(x,y)
            if done:
                path=[q]
                while path[-1] in prev:path.append(prev[path[-1]])
                pts=[v(sx+i*step,sy+j*step) for i,j in reversed(path)]
                if goal:pts.append(end)
                return pts
            for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
                n=(q[0]+dx,q[1]+dy);nx,ny=sx+n[0]*step,sy+n[1]*step
                if abs(nx-sx)>radius or abs(ny-sy)>radius:continue
                if not (50.8<nx<189.2 and 50.8<ny<169.2):continue
                if n not in cache:cache[n]=self.clear(k.SHAPE_CIRCLE(v(nx,ny),mm(self.width/2+.015)),nx,ny)
                if not cache[n]:continue
                if not self.clear(k.SHAPE_SEGMENT(v(x,y),v(nx,ny),mm(self.width)),(x+nx)/2,(y+ny)/2):continue
                c=cost[q]+math.hypot(dx,dy)*step
                if c>=cost.get(n,1e9):continue
                cost[n]=c;prev[n]=q;h=0 if goal is None else math.hypot(nx-goal[0],ny-goal[1])
                heapq.heappush(queue,(c+h,next(serial),n))
        raise RuntimeError('No local path for '+self.net)
def add_path(b,net,pts,width=.25,layer=k.F_Cu):
    # Collapse consecutive collinear segments before saving.
    out=[pts[0]]
    for i in range(1,len(pts)-1):
        a,c,d=pts[i-1],pts[i],pts[i+1]
        if (c.x-a.x)*(d.y-c.y)!=(c.y-a.y)*(d.x-c.x):out.append(c)
    out.append(pts[-1])
    for a,c in zip(out,out[1:]):
        if a==c:continue
        t=k.PCB_TRACK(b);t.SetStart(a);t.SetEnd(c);t.SetWidth(mm(width));t.SetLayer(layer);t.SetNet(b.FindNet(net));b.Add(t)
