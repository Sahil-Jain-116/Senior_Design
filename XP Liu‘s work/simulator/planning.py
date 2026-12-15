"""Short collision-checked routes around the estimated leader footprint only."""
import heapq
import math
import numpy as np
from model import rotation


def alignment_clearance(pose,cfg):
    """Minimum rectangle separation while rotating from current to leader yaw."""
    # Work in the leader frame, keeping centers fixed throughout the turn.
    center=-rotation(-pose[2])@np.array(pose[:2])
    angles=np.linspace(-pose[2],0.,25)
    return float(np.min(footprint_gap(center[0],center[1],angles,cfg.footprint_length,cfg.footprint_width)))


def clear_segment(a,b,half):
    """Slab intersection against the interior of an inflated rectangle."""
    low,high=0.,1.
    for i in range(2):
        delta=b[i]-a[i]
        if abs(delta)<1e-10:
            if abs(a[i])>=half[i]:
                return True
        else:
            t0,t1=sorted(((-half[i]-a[i])/delta,(half[i]-a[i])/delta))
            low,high=max(low,t0),min(high,t1)
            if high<=low:
                return True
    return high<=0 or low>=1


def parking_guide(pose,cfg,distance):
    """Use the direct parking target unless the leader blocks its segment.

    The follower's circumscribed radius protects every heading. Graph vertices
    have extra clearance for curved tracking; no ground-truth pose is used.
    """
    p=np.array(pose[:2]);r=rotation(pose[2])
    start=-r.T@p
    goal=np.array([-distance,0.])
    radius=math.hypot(cfg.footprint_length,cfg.footprint_width)/2
    half=np.array([cfg.footprint_length,cfg.footprint_width])/2+radius+.005
    direct=p+r@goal
    if clear_segment(start,goal,half):
        return direct,False
    margin=.065
    if np.all(np.abs(start)<half):
        # Retreat from a conservative envelope before attempting to pass it.
        axis=int(np.argmin(half-np.abs(start)))
        exit_point=start.copy()
        exit_point[axis]=math.copysign(half[axis]+margin,start[axis] or -1)
        return p+r@exit_point,True
    corners=[np.array([sx,sy])*(half+margin) for sx,sy in ((-1,-1),(-1,1),(1,-1),(1,1))]
    nodes=[start,goal,*corners]
    queue=[(0.,0,[0])];best={0:0.}
    while queue:
        cost,index,path=heapq.heappop(queue)
        if index==1:
            # Look through a nearby corner only when the shortcut remains clear.
            waypoint=nodes[path[1]]
            if len(path)>2:
                first=np.linalg.norm(waypoint-start)
                if first<.15:
                    direction=nodes[path[2]]-waypoint
                    candidate=waypoint+direction*min(1,(.15-first)/max(np.linalg.norm(direction),1e-9))
                    if clear_segment(start,candidate,half):
                        waypoint=candidate
            return p+r@waypoint,True
        if cost>best[index]+1e-9:
            continue
        for j,node in enumerate(nodes):
            if j in path or not clear_segment(nodes[index],node,half):
                continue
            next_cost=cost+float(np.linalg.norm(node-nodes[index]))
            if next_cost<best.get(j,float('inf')):
                best[j]=next_cost
                heapq.heappush(queue,(next_cost,j,path+[j]))
    return np.zeros(2),True


def footprint_gap(x, y, angle, length, width):
    """SAT separating-axis gap for equal rectangles; positive means separated.

    Vectorized over pose hypotheses. This is not Euclidean clearance.
    """
    c, s = np.cos(angle), np.sin(angle)
    l, w = length/2, width/2
    ex = l + l*np.abs(c) + w*np.abs(s)
    ey = w + l*np.abs(s) + w*np.abs(c)
    return np.maximum.reduce([np.abs(x)-ex, np.abs(y)-ey,
                              np.abs(x*c+y*s)-ex, np.abs(-x*s+y*c)-ey])

def parking_wheel_guard(pose, requested, previous, telemetry, cfg, limit):
    """Check curved, rate-limited wheel commands against the estimated leader.

    Rollouts use received odometry, a provisional 100 ms command/telemetry
    allowance and 200 ms motor response, never simulator truth or its motor_tau.
    This is a local leader-footprint guard, not a general obstacle safety proof.
    """
    if math.hypot(*pose[:2]) > .75:
        return requested
    v = (requested[0]+requested[1])/2
    w = (requested[1]-requested[0])/cfg.track
    # Keep the proposed arc when safe; otherwise try tighter/slower turns,
    # stopping, then a small retreat to create room for a turn.
    # Never undo a forward-speed restriction imposed by the ToF guard.
    vs = np.array([v, .5*v, 0., .5*v, 0., -.025, -.025, -.04, 0., min(.025,max(v,0.)), 0.])
    ws = np.array([w, w, w, .5*w, .5*w, 0., .5*w, 0., -w, 0., 0.])
    targets = np.column_stack((vs-cfg.track*ws/2, vs+cfg.track*ws/2))
    targets *= np.minimum(1., limit/np.maximum(np.max(np.abs(targets),axis=1),1e-9))[:,None]
    n = len(vs)
    command = np.tile(previous,(n,1))
    vb, wb = telemetry[1]['v'], telemetry[1]['w']
    wheels = np.tile([vb-cfg.track*wb/2, vb+cfg.track*wb/2],(n,1))
    bx, by, ba = np.zeros(n), np.zeros(n), np.zeros(n)
    ax, ay, aa = pose
    va, wa = telemetry[0]['v'], telemetry[0]['w']
    gap = np.full(n, np.inf)
    h = .05
    acceleration = max(.2,2*limit)
    for step in range(16):
        if step >= 2:
            command += np.clip(targets-command,-acceleration*h,acceleration*h)
        wheels += (1-math.exp(-h/.2))*(command-wheels)
        bv = (wheels[:,0]+wheels[:,1])/2
        bw = (wheels[:,1]-wheels[:,0])/cfg.track
        bx += bv*np.cos(ba+bw*h/2)*h
        by += bv*np.sin(ba+bw*h/2)*h
        ba += bw*h
        ax += va*math.cos(aa+wa*h/2)*h
        ay += va*math.sin(aa+wa*h/2)*h
        aa += wa*h
        dx,dy = ax-bx,ay-by
        x,y = dx*np.cos(ba)+dy*np.sin(ba), -dx*np.sin(ba)+dy*np.cos(ba)
        gap = np.minimum(gap,footprint_gap(x,y,aa-ba,cfg.footprint_length,cfg.footprint_width))
    # When already inside the preferred margin, permit a non-worsening escape
    # instead of rejecting every candidate simply because it starts too close.
    initial=float(footprint_gap(*pose,cfg.footprint_length,cfg.footprint_width))
    margin=min(.012,max(.001,initial-.002))
    safe = np.flatnonzero(gap >= margin)
    if len(safe):
        return targets[safe[0]]
    # Do not initiate a guessed escape when every modeled motion is unsafe.
    return np.zeros(2)
