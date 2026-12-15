"""Simulation orchestration. Ground truth is used only here and by the scorer."""
from dataclasses import asdict
import heapq
import math
import numpy as np
from model import Config, Robot, relative, rotation, wrap, uwb_range, plate_range, rectangle, overlap, segment_hit, visible_tag
from algorithm import RelativeEKF, FollowController
from gamepad import deadzone


class Simulation:
    dt = .02

    def __init__(self, config=None):
        self.cfg = (config or Config()).validate()
        c = self.cfg
        self.tick = 0
        self.robots = [Robot(0,0,0),Robot(-c.drive_distance-.03,c.initial_lateral,math.radians(c.initial_yaw))]
        if c.random_start:
            rng=np.random.default_rng(c.start_seed)
            for _ in range(100):
                a=Robot(*rng.uniform(-.6,.6,2),rng.uniform(-math.pi,math.pi))
                distance=rng.uniform(max(.60,math.hypot(c.footprint_length,c.footprint_width)+.18),max(1.15,math.hypot(c.footprint_length,c.footprint_width)+.6))
                bearing=a.yaw+math.pi+rng.uniform(-.7,.7)
                b=Robot(a.x+distance*math.cos(bearing),a.y+distance*math.sin(bearing),wrap(bearing+math.pi+rng.uniform(-.1,.1)))
                if not overlap(rectangle(a.pose(),c.footprint_length,c.footprint_width),rectangle(b.pose(),c.footprint_length,c.footprint_width)) and visible_tag(relative(a,b),c) is not None:
                    self.robots=[a,b]
                    break
            else:
                raise ValueError('No visible random start fits the current geometry and camera settings')
        self.path_curvatures=np.random.default_rng(c.path_seed).uniform(-1.,1.,7)
        self.path_curvatures[[0,-2,-1]]=0.
        self.planned_path=[]
        if c.scenario=='random_path':
            x,y,yaw=self.robots[0].pose()
            self.planned_path.append([x,y])
            for elapsed in np.arange(0,c.drive_time,.1):
                v,w=self.random_drive(float(elapsed))
                x+=v*math.cos(yaw+w*.05)*.1;y+=v*math.sin(yaw+w*.05)*.1;yaw+=w*.1
                self.planned_path.append([x,y])
        self.rng = {name:np.random.default_rng(c.seed+i*101) for i,name in enumerate(["camera","uwb","tof","encoder","wifi"])}
        self.filter = RelativeEKF(c)
        self.control = FollowController(c)
        self.telemetry = [{"v":0.,"w":0.,"time":-100.} for _ in range(2)]
        self.tof = [(None,-100.),(None,-100.)]
        self.last_counts = [None,None]
        self.next_sample = {name:0. for name in ("camera","uwb","tof","encoder")}
        self.queue = []
        self.sequence = 0
        self.commands = [[0.,0.],[0.,0.]]
        self.command_time = [-100.,-100.]
        self.latest = {"camera":None,"uwb":[None]*4,"tof":[None]*2,"encoder":None}
        self.packet_counts = {name:{"generated":0,"dropped":0,"delivered":0} for name in self.rng}
        self.faults = {"vision":False,"nlos":False,"wifi":False,"obstacle":False}
        self.logs = []
        self.measurements = []
        self.events = []
        self.paths = [[],[]]
        self.collision = False
        self.score_still = 0.
        self.stop_start = None
        self.score_leader_started = c.scenario not in ('gamepad','keyboard')
        self.park_pass = False
        self.park_time = None
        self.moving_errors = []
        self.metrics = {}
        self.obstacles = []
        self.manual={'v':0.,'w':0.,'time':-100.,'connected':False,'held':False,'ready':False}
        self.manual_seen=False
        self.manual_center_required=True
        self.manual_samples=[]
        self.following_enabled=c.scenario not in ('gamepad','keyboard')
        if not self.following_enabled:
            self.control.state,self.control.reason='IDLE','Following disabled; press A to start'
        self.event("READY","Seeded sensor models ready")

    @property
    def t(self):
        return self.tick*self.dt

    def event(self,state,message):
        self.events.append({"time":round(self.t,2),"state":state,"message":message})

    def active(self,name):
        c=self.cfg
        automatic = c.fault_start<=self.t<c.fault_start+c.fault_duration
        return self.faults[name] or (automatic and c.scenario=={"vision":"occlusion","nlos":"nlos","wifi":"wifi","obstacle":"obstacle"}[name])

    def put(self,kind,z,delay,drop,**kwargs):
        stats=self.packet_counts[kind]
        stats["generated"]+=1
        if self.rng[kind].random()<drop or (kind!="wifi" and self.active("wifi")):
            stats["dropped"]+=1
            return
        self.sequence+=1
        packet={"kind":kind,"z":z,"tick":self.tick,"sample_time":self.t,**kwargs}
        # All sensor delays are end-to-end capture-to-PC delays.
        heapq.heappush(self.queue,(self.t+delay,self.sequence,packet))

    def leader_request(self):
        c=self.cfg
        if self.control.latched or self.collision:
            return [0.,0.]
        if c.scenario in ('gamepad','keyboard'):
            m=self.manual
            if self.t-m['time']>.15 or not m['connected'] or not m['ready']:
                return [0.,0.]
            wheels=np.array([m['v']-c.track*m['w']/2,m['v']+c.track*m['w']/2])
            wheels*=min(1,c.max_wheel_speed/max(np.max(np.abs(wheels)),1e-9))
            return wheels.tolist()
        if self.t<1 or self.t>=c.drive_time+1:
            return [0.,0.]
        if c.scenario=="stop_go" and 6<=self.t<9:
            return [0.,0.]
        v=c.leader_speed
        w=v/2 if c.scenario=="arc" else (.065*math.sin((self.t-1)*.38) if c.scenario=="s_curve" else 0)
        if c.scenario=='random_path':
            v,w=self.random_drive(self.t-1)
        wheels=np.array([v-c.track*w/2,v+c.track*w/2])
        wheels*=min(1,c.max_wheel_speed/max(abs(wheels)))
        return wheels.tolist()

    def random_drive(self,elapsed):
        """Seeded smooth curvature commands; the last segment straightens to park."""
        u=float(np.clip(elapsed/self.cfg.drive_time,0,1))*6
        index=min(5,int(u));blend=(1-math.cos(math.pi*(u-index)))/2
        curvature=(1-blend)*self.path_curvatures[index]+blend*self.path_curvatures[index+1]
        v=min(self.cfg.leader_speed,.22,self.cfg.max_wheel_speed*.6)
        return v,v*float(curvature)

    def disarm_gamepad(self):
        self.manual_center_required=True
        self.manual.update(v=0.,w=0.,ready=False,held=False,time=-100.)
        # Pausing freezes the plant. Do not replay queued motion upon resume.
        self.commands[0]=[0.,0.]
        self.queue=[q for q in self.queue if not(q[2]['kind']=='wifi' and q[2]['robot']==0)]
        heapq.heapify(self.queue)

    def set_gamepad(self,pad):
        if self.cfg.scenario not in ('gamepad','keyboard'):
            return
        connected=pad['connected']
        held=connected and pad['buttons']['rb']
        x,y=pad['axes'][:2]
        lt,rt=pad.get('triggers',[0.,0.])
        if not connected and self.manual_seen:
            self.control.stop('Gamepad disconnected; reset to restart')
            self.manual_center_required=True
        if connected:
            if not self.manual_seen:
                self.event('GAMEPAD','Release triggers and center steering to drive')
            self.manual_seen=True
            if pad['buttons']['b']:
                self.emergency_stop('Gamepad B: operator stop')
            if abs(x)<=self.cfg.gamepad_deadzone and max(lt,rt)<=.05:
                self.manual_center_required=False
        active=connected and not self.manual_center_required and not self.control.latched
        throttle,brake=deadzone(rt,.05),deadzone(lt,.05)
        v=throttle*self.cfg.leader_speed
        measured_v=self.telemetry[0]['v']
        if brake>0:
            v=0. if throttle>0 or measured_v>.008 else -brake*self.cfg.leader_speed*.5
        # Blend low-speed pivot steering into moving steering without a mode jump.
        steering=-deadzone(x,self.cfg.gamepad_deadzone)*self.cfg.gamepad_turn_rate
        speed_fraction=min(1,abs(v)/self.cfg.leader_speed)
        pivot_fraction=max(0,1-abs(measured_v)/.04) if v==0 else 0.
        w=steering*max(speed_fraction,pivot_fraction)*(-1 if v<0 else 1)
        self.manual={'v':v if active else 0.,'w':w if active else 0.,
                     'throttle':throttle,'brake':brake,
                     'connected':connected,'held':held,'ready':not self.manual_center_required,'time':self.t}
        self.manual_samples.append({'time':round(self.t,3),'packet':pad.get('packet',0),'axes':pad['axes'],
                                    'buttons':pad['buttons'],'triggers':[lt,rt],**self.manual})

    def set_following(self,enabled):
        if self.cfg.scenario not in ('gamepad','keyboard') or self.control.latched or enabled==self.following_enabled:
            return
        self.following_enabled=enabled
        self.control=FollowController(self.cfg)
        self.control.leader_started=enabled
        if enabled:
            self.control.state,self.control.reason='ACQUIRE','Waiting for AprilTag'
        self.commands[1]=[0.,0.]
        self.queue=[q for q in self.queue if not(q[2]['kind']=='wifi' and q[2]['robot']==1)]
        heapq.heapify(self.queue)
        self.score_leader_started=enabled
        self.stop_start=None
        self.score_still=0.
        self.park_pass=False
        self.park_time=None
        if not enabled:
            self.control.state,self.control.reason='IDLE','Following disabled; press A to start'
        self.event(self.control.state,'Following enabled' if enabled else self.control.reason)

    def emergency_stop(self,reason='Operator stop'):
        if not self.control.latched:
            self.control.stop(reason)
            self.event('SAFE_STOP',reason)
        self.commands=[[0.,0.],[0.,0.]]
        self.queue=[q for q in self.queue if q[2]['kind']!='wifi']
        heapq.heapify(self.queue)
        self.disarm_gamepad()

    def samples(self):
        c=self.cfg
        state=relative(*self.robots)
        for kind in self.next_sample:
            if self.t+1e-8<self.next_sample[kind]:
                continue
            self.next_sample[kind]+=1/getattr(c,kind+"_hz")
            rng=self.rng[kind]
            delay,drop=getattr(c,kind+"_delay"),getattr(c,kind+"_drop")
            if kind=="encoder":
                step=math.pi*c.wheel_diameter/c.encoder_counts
                for index,robot in enumerate(self.robots):
                    counts=np.rint(np.array([robot.wheel_l,robot.wheel_r])/step)
                    old=self.last_counts[index]
                    self.last_counts[index]=(counts,self.t)
                    if old is not None:
                        vel=(counts-old[0])*step/(self.t-old[1])
                        vel=vel*(1+c.encoder_scale)+rng.normal(0,c.encoder_sigma,2)
                        self.put(kind,vel.tolist(),delay,drop,robot=index)
            elif kind=="camera":
                visible=visible_tag(state,c)
                if visible and not self.active("vision") and not self.obstacles:
                    z=state+np.array([c.camera_bias,0,0])+rng.normal(0,[c.camera_sigma,c.camera_sigma,math.radians(c.camera_angle_sigma)])
                    z[2]=wrap(z[2])
                    self.put(kind,z.tolist(),delay,drop,face=visible)
                else:
                    self.packet_counts[kind]["generated"]+=1
                    self.packet_counts[kind]["dropped"]+=1
            elif kind=="uwb":
                for index,(a,b) in enumerate([(1,1),(1,-1),(-1,1),(-1,-1)]):
                    if not c.uwb_links & (1<<index):
                        continue
                    nlos=self.active("nlos") or bool(self.obstacles)
                    bias=c.uwb_nlos_bias if nlos else 0
                    z=uwb_range(state,a,b,c.uwb_baseline)+c.uwb_bias+bias+rng.normal(0,c.uwb_sigma*(2 if nlos else 1))
                    self.put(kind,max(.001,z),delay,drop,sides=[a,b],index=index)
            elif kind=="tof":
                for index,side in enumerate((1,-1)):
                    value=plate_range(state,side,c)
                    follower=self.robots[1]
                    origin=np.array([follower.x,follower.y])+rotation(follower.yaw)@np.array([c.shell_length/2,side*c.tof_baseline/2])
                    for obs in self.obstacles:
                        for angle in np.linspace(-math.radians(9),math.radians(9),5):
                            direction=np.array([math.cos(follower.yaw+angle),math.sin(follower.yaw+angle)])
                            for p,q in zip(obs,np.roll(obs,-1,axis=0)):
                                d=segment_hit(origin,direction,p,q)
                                if d is not None and .001<=d<=1.2:
                                    value=min(value if value is not None else 99,d)
                    z=None if value is None else max(.001,value+c.tof_bias+rng.normal(0,c.tof_sigma))
                    self.put(kind,z,delay,drop,side=side,index=index,vision_age=self.t-self.filter.last_vision)

    def step(self,count=1):
        for _ in range(count):
            if (self.t>=120 and self.cfg.scenario not in ('gamepad','keyboard')) or self.collision:
                break
            self.tick+=1
            c=self.cfg
            for i,robot in enumerate(self.robots):
                command=self.commands[i] if self.t-self.command_time[i]<=.1 else [0,0]
                robot.step(command,c,self.dt,c.slip if i==1 else c.slip*.6)
            if self.active("obstacle"):
                if not self.obstacles:
                    f=self.robots[1]
                    p=np.array([f.x,f.y])+rotation(f.yaw)@np.array([c.shell_length/2+.20,0])
                    self.obstacles=[rectangle([*p,f.yaw],.035,.35)]
                    self.event("OBSTACLE","A physical barrier appeared in front of B")
            else:
                self.obstacles=[]
            self.samples()
            observations=[]
            while self.queue and self.queue[0][0]<=self.t+1e-8:
                _,_,p=heapq.heappop(self.queue)
                kind=p["kind"]
                self.packet_counts[kind]["delivered"]+=1
                self.measurements.append({"arrival_time":round(self.t,3),**p})
                if kind=="wifi":
                    i=p["robot"]
                    if p["sample_time"]>self.command_time[i] and self.t-p["sample_time"]<=.1:
                        self.commands[i]=p["z"]
                        self.command_time[i]=p["sample_time"]
                elif kind=="encoder":
                    i=p["robot"]
                    if p["sample_time"]>self.telemetry[i]["time"]:
                        l,r=p["z"]
                        self.telemetry[i]={"v":(l+r)/2,"w":(r-l)/c.track,"time":p["sample_time"]}
                        self.latest[kind]={"time":p["sample_time"],"value":p["z"]}
                elif kind=="tof":
                    if p["sample_time"]>self.tof[p["index"]][1]:
                        self.tof[p["index"]]=(p["z"],p["sample_time"])
                        self.latest[kind][p["index"]]={"time":p["sample_time"],"value":p["z"]}
                    if p["z"] is not None:
                        observations.append(p)
                else:
                    if kind=="camera":
                        self.latest[kind]={"time":p["sample_time"],"value":p["z"],"face":p.get("face")}
                    else:
                        self.latest[kind][p["index"]]={"time":p["sample_time"],"value":p["z"]}
                    observations.append(p)
            u=[self.telemetry[0]["v"],self.telemetry[0]["w"],self.telemetry[1]["v"],self.telemetry[1]["w"]]
            self.filter.advance(self.tick,u,observations,self.dt)
            old_state=self.control.state
            requested=self.control.compute(self.t,self.dt,self.filter,self.telemetry,self.tof) if self.following_enabled else [0.,0.]
            if old_state!=self.control.state:
                self.event(self.control.state,self.control.reason)
            for i,cmd in enumerate((self.leader_request(),requested)):
                self.put("wifi",cmd,c.wifi_delay,1 if self.active("wifi") else c.wifi_drop,robot=i)
            shapes=[rectangle(r.pose(),c.footprint_length,c.footprint_width) for r in self.robots]
            if overlap(*shapes) or any(overlap(s,o) for s in shapes for o in self.obstacles):
                self.collision=True
                self.control.stop("Physical collision: simulation halted")
                self.event("COLLISION","Truth scorer detected footprint contact")
            self.score()
            if self.tick%5==0:
                for i,r in enumerate(self.robots):
                    self.paths[i].append([r.x,r.y])
        return self.snapshot()

    def score(self):
        c=self.cfg
        a,b=self.robots
        rel=relative(a,b)
        error=rel[:2]-rotation(rel[2])@np.array([c.park_distance,0])
        position=float(np.linalg.norm(error))
        angle=abs(wrap(rel[2]))
        v_a=max(abs(a.left),abs(a.right))
        v_b=max(abs(b.left),abs(b.right))
        # The scorer independently observes actual movement before timing a stop.
        if v_a>.005 and self.following_enabled:
            self.score_leader_started=True
        if self.t>2 and v_a>.005 and self.following_enabled:
            moving=float(np.linalg.norm(rel[:2]-rotation(rel[2])@np.array([c.drive_distance,0])))
            self.moving_errors.append(moving)
            self.stop_start=None
            self.score_still=0
            self.park_pass=False
            self.park_time=None
        elif self.t>2 and self.score_leader_started and self.stop_start is None:
            self.stop_start=self.t
        at_pose=position<=.05 and angle<=math.radians(5) and v_a<.003 and v_b<.003 and not self.collision
        self.score_still=self.score_still+self.dt if at_pose else 0
        if self.stop_start is not None and self.score_still>=1 and self.t-self.stop_start<=30 and not self.park_pass:
            self.park_pass=True
            self.park_time=self.t-self.stop_start
            self.event("PASS","Truth: <=5 cm / 5 deg, stopped for 1 s within 30 s")
        estimate_error=None if self.filter.x is None else float(np.linalg.norm(self.filter.x[:2]-rel[:2]))
        # Longitudinal projected shell gap; show lateral/yaw errors separately.
        gap=float((rotation(-a.yaw)@np.array([a.x-b.x,a.y-b.y]))[0]-c.shell_length)
        sigma=None if self.filter.P is None else 2*math.sqrt(max(np.linalg.eigvalsh(self.filter.P[:2,:2])))
        self.metrics={"position_error":position,"heading_error":math.degrees(angle),"shell_gap":gap,"lateral_error":float(error[1]),
                      "estimate_error":estimate_error,"uncertainty_2sigma":sigma,"parking_pass":self.park_pass,"parking_time":self.park_time,
                      "stopped_hold":self.score_still,"stop_elapsed":None if self.stop_start is None else self.t-self.stop_start,
                      "moving_legacy_fraction":None if not self.moving_errors else sum(x<=.15 for x in self.moving_errors)/len(self.moving_errors)}
        if self.tick%5==0:
            self.logs.append({"time":round(self.t,2),"state":self.control.state,**self.metrics,
                              "vision_age":max(0,self.t-self.filter.last_vision),"leader_v":(a.left+a.right)/2,
                              "left_speed":b.left,"right_speed":b.right,"tof_left":self.tof[0][0],"tof_right":self.tof[1][0],
                              "leader_x":a.x,"leader_y":a.y,"leader_yaw":a.yaw,"follower_x":b.x,"follower_y":b.y,"follower_yaw":b.yaw,
                              "estimate_x":None if self.filter.x is None else float(self.filter.x[0]),
                              "estimate_y":None if self.filter.x is None else float(self.filter.x[1]),
                              "estimate_yaw":None if self.filter.x is None else float(self.filter.x[2])})

    def snapshot(self):
        return {"time":round(self.t,3),"config":asdict(self.cfg),"robots":[r.pose() for r in self.robots],"planned_path":self.planned_path,
                "estimate":None if self.filter.x is None else self.filter.x.tolist(),
                "covariance":None if self.filter.P is None else self.filter.P.tolist(),"paths":self.paths,
                "state":self.control.state,"reason":self.control.reason,"metrics":self.metrics,"sensors":self.latest,
                "manual":self.manual,"following_enabled":self.following_enabled,
                "counts":self.packet_counts,"accepted":self.filter.accepted,"rejected":self.filter.rejected,"tof_updates":self.filter.tof_updates,
                "target_distance":self.control.distance,"collision":self.collision,"faults":self.faults,
                "guidance_target":self.control.target,
                "active_faults":{k:self.active(k) for k in self.faults},"obstacles":[o.tolist() for o in self.obstacles],
                "events":self.events[-25:],"history":self.logs[-600:]}
