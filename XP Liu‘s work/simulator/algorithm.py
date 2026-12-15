"""Replaceable estimator and controller; this module never receives plant truth."""
import math
import numpy as np
from model import wrap, rotation, uwb_range, plate_range


class RelativeEKF:
    """Relative pose EKF with a one-second replay window for delayed observations."""
    def __init__(self, cfg):
        self.cfg = cfg
        self.frames = []
        self.base = (None, None)
        self.x, self.P = None, None
        self.rejected = 0
        self.accepted = 0
        self.tof_updates = 0
        self.last_vision = -100
        self.uwb_times = [-100.]*4

    @property
    def last_directional_uwb(self):
        # Require accepted ranges at both follower antennas for recovery guidance.
        return min(max(self.uwb_times[0::2]),max(self.uwb_times[1::2]))

    def advance(self, tick, velocities, observations, dt):
        self.frames.append({"tick": tick, "u": velocities, "obs": [], "after": (None,None)})
        first = len(self.frames)-1
        for obs in observations:
            indexes = [i for i,f in enumerate(self.frames) if f["tick"] == obs["tick"]]
            if indexes:
                i = indexes[0]
                self.frames[i]["obs"].append(obs)
                first = min(first, i)
            else:
                self.rejected += 1
        old = self.frames[first-1]["after"] if first else self.base
        x = None if old[0] is None else old[0].copy()
        P = None if old[1] is None else old[1].copy()
        for frame in self.frames[first:]:
            if x is not None:
                va, wa, vb, wb = frame["u"]
                px, py, angle = x
                F = np.array([[1, wb*dt, -va*math.sin(angle)*dt],[-wb*dt,1,va*math.cos(angle)*dt],[0,0,1]])
                x = x + dt*np.array([va*math.cos(angle)-vb+wb*py,va*math.sin(angle)-wb*px,wa-wb])
                x[2] = wrap(x[2])
                # Process noise represents unmodelled slip and telemetry error.
                q = .006 + self.cfg.slip*.10 + self.cfg.encoder_sigma
                P = F @ P @ F.T + np.diag([q*q,q*q,math.radians(2)**2])*dt
            ranges=[o for o in frame['obs'] if o['kind']=='uwb']
            common_bias=False
            if x is not None and len(ranges)>=2:
                residuals=[o['z']-uwb_range(x,*o['sides'],self.cfg.uwb_baseline) for o in ranges]
                # A common positive jump is characteristic of an obstructed path.
                # This is a conservative residual heuristic, not an NLOS oracle.
                common_bias=float(np.median(residuals))>max(.08,3*self.cfg.uwb_sigma)
            for obs in sorted(frame["obs"], key=lambda o: (o["kind"] != "camera",o["kind"])):
                if obs["kind"] == "camera":
                    R = np.diag([max(self.cfg.camera_sigma,.0005)**2]*2+[max(math.radians(self.cfg.camera_angle_sigma),.001)**2])
                    if x is None:
                        x, P = np.array(obs["z"], dtype=float), R.copy()
                        ok = True
                    else:
                        x, P, ok = self.update(x,P,np.array(obs["z"]),x,np.eye(3),R,angle_index=2)
                    if ok:
                        self.last_vision = max(self.last_vision, obs["tick"]*dt)
                elif x is not None and obs["kind"] == "uwb":
                    a, b = obs["sides"]
                    fun = lambda s: uwb_range(s,a,b,self.cfg.uwb_baseline)
                    if common_bias:
                        ok=False
                    else:
                        x,P,ok = self.scalar(x,P,obs["z"],fun,max(self.cfg.uwb_sigma,.002)**2)
                    if ok:
                        link=(0 if a>0 else 2)+(0 if b>0 else 1)
                        self.uwb_times[link]=max(self.uwb_times[link],obs['tick']*dt)
                elif x is not None and obs["kind"] == "tof":
                    fun = lambda s: plate_range(s,obs["side"],self.cfg)
                    prediction = fun(x)
                    # Association uses predicted geometry and recent vision, never truth labels.
                    ok = False
                    if (prediction is not None and obs.get("vision_age",100) < .5 and
                        abs(x[2]) < math.radians(20) and abs(obs["z"]-prediction) < .05):
                        x,P,ok = self.scalar(x,P,obs["z"],fun,max(self.cfg.tof_sigma,.002)**2)
                else:
                    ok = False
                # Count each packet once, even when a delayed packet triggers replay.
                if not obs.get("counted"):
                    self.accepted += int(ok)
                    self.rejected += int(not ok)
                    self.tof_updates += int(ok and obs["kind"] == "tof")
                    obs["counted"] = True
            frame["after"] = (None if x is None else x.copy(),None if P is None else P.copy())
        self.x, self.P = x, P
        while len(self.frames) > round(1/dt):
            self.base = self.frames.pop(0)["after"]

    def scalar(self,x,P,z,fun,variance):
        value = fun(x)
        if value is None:
            return x,P,False
        H = np.zeros((1,3))
        for i in range(3):
            shifted = x.copy()
            shifted[i] += 1e-5
            v = fun(shifted)
            if v is None:
                return x,P,False
            H[0,i] = (v-value)/1e-5
        return self.update(x,P,np.array([z]),np.array([value]),H,np.array([[variance]]))

    @staticmethod
    def update(x,P,z,pred,H,R,angle_index=None):
        innovation = z-pred
        if angle_index is not None:
            innovation[angle_index] = wrap(innovation[angle_index])
        S = H @ P @ H.T + R
        if float(innovation @ np.linalg.solve(S,innovation)) > (16 if len(z)>1 else 9):
            return x,P,False
        K = np.linalg.solve(S,H @ P).T
        result = x + K @ innovation
        result[2] = wrap(result[2])
        I = np.eye(3)-K@H
        covariance = I@P@I.T + K@R@K.T
        return result,(covariance+covariance.T)/2,True


from planning import parking_guide,alignment_clearance,parking_wheel_guard


class FollowController:
    def __init__(self,cfg):
        self.cfg = cfg
        self.state = "ACQUIRE"
        self.reason = "Waiting for AprilTag"
        self.latched = False
        self.still_for = 0
        self.settled_for = 0
        self.park_started = None
        self.distance = cfg.drive_distance
        self.last_command = np.zeros(2)
        self.leader_started = cfg.scenario not in ('gamepad','keyboard')
        self.motion_for = 0.
        self.target = None
        self.recovering = False
        self.aligning = False
        self.alignment_drift_for = 0.
        self.completed = False
        self.turn_staging = False
        self.staged_approach = False
        self.parking_interventions = 0
        if not self.leader_started:
            self.state,self.reason = 'WAIT','Waiting for leader to start'

    def stop(self,reason):
        self.latched = True
        self.state,self.reason = "SAFE_STOP",reason
        self.last_command[:] = 0
        self.target = None
        return [0.,0.]

    def compute(self,t,dt,tracker,telemetry,tof):
        c = self.cfg
        if self.latched:
            return [0.,0.]
        if t > .5 and any(t-item["time"] > .25 for item in telemetry):
            return self.stop("Wheel telemetry stale")
        if any(z is not None and t-stamp < .2 and z < .045 for z,stamp in tof):
            return self.stop("Front clearance below 4.5 cm")
        va,wa = telemetry[0]["v"],telemetry[0]["w"]
        if not self.leader_started:
            # Confirm movement from received odometry, not joystick commands or truth.
            moving = t-telemetry[0]['time'] <= .25 and (abs(va)>.008 or abs(wa)>.08)
            self.motion_for = self.motion_for+dt if moving else 0.
            self.leader_started = self.motion_for >= .1
            if not self.leader_started:
                self.state,self.reason = 'WAIT','Waiting for leader to start'
                self.last_command[:] = 0
                self.target = None
                return [0.,0.]
        if tracker.x is None:
            self.state,self.reason = 'ACQUIRE','Waiting for AprilTag'
            return [0.,0.]
        age = t-tracker.last_vision
        sigma = math.sqrt(max(np.linalg.eigvalsh(tracker.P[:2,:2])))
        if c.policy == 'strict' and age>.15:
            return self.stop("Vision prediction window expired")
        if t-max(tracker.last_vision,tracker.last_directional_uwb)>c.prediction_timeout:
            return self.stop('No reliable visual or UWB updates')
        if 2*sigma > c.uncertainty_limit:
            return self.stop("Position uncertainty too large")
        self.still_for = self.still_for+dt if abs(va)<.008 and abs(wa)<.08 else 0
        # Let a short docking turn finish on UWB/odometry instead of repeatedly
        # abandoning the close target whenever the tag leaves the image edge.
        if age>.25 and self.park_started is None:
            self.recovering=True
        if self.recovering:
            if age<=.15:
                self.recovering=False
            else:
                self.park_started=None
                self.settled_for=0
                return self.recover(dt,tracker,tof,t,va)
        parking = self.still_for > .5 and t > 2
        if parking and self.park_started is None:
            self.park_started = t
        if not parking:
            self.park_started = None
            self.settled_for = 0
            self.completed = False
            self.turn_staging = False
            self.staged_approach = False
        if parking and self.completed:
            # Completion is a stopped state, not a fresh position-control request
            # on every noisy sensor sample. Leader odometry releases this hold.
            self.state,self.reason="COMPLETE","Estimated pose settled for 1 s"
            self.last_command[:]=0
            return [0.,0.]
        x,y,psi=tracker.x
        longitudinal,lateral=rotation(-psi)@np.array([x,y])
        final_error=np.linalg.norm(np.array([x,y])-rotation(psi)@np.array([c.park_distance,0.]))
        staging_distance=max(c.park_distance+.06,c.footprint_length/2+math.hypot(c.footprint_length,c.footprint_width)/2+.06)
        # Clear endpoints do not imply a clear turn: a rectangular car's corner
        # can hit the leader halfway through final heading alignment.
        needs_turn_room=(parking and not self.turn_staging and not self.staged_approach
                         and final_error<.06 and abs(psi)>math.radians(15)
                         and alignment_clearance(tracker.x,c)<.015)
        if needs_turn_room:
            self.turn_staging=True
            self.staged_approach=True
            self.aligning=False
            self.settled_for=0.
            self.distance=max(self.distance,staging_distance)
        if self.turn_staging and abs(psi)<math.radians(8) and abs(lateral)<.04:
            self.turn_staging=False
            self.aligning=False
        desired_distance = (staging_distance if self.turn_staging else c.park_distance) if parking else c.drive_distance
        self.distance += float(np.clip(desired_distance-self.distance,-.09*dt,.09*dt))
        e = np.array([x,y])-rotation(psi)@np.array([self.distance,0.])
        routing=False
        if parking:
            e,routing=parking_guide(tracker.x,c,self.distance)
        self.target=e.tolist()
        self.state = "PARK" if parking else "FOLLOW"
        self.reason = "Aligning with rear plate" if parking else "Loose following"
        maneuvering=routing or self.turn_staging
        limit = min(c.max_wheel_speed,.12 if maneuvering else .05) if parking else c.max_wheel_speed
        alignment_error=np.linalg.norm(np.array([x,y])-rotation(psi)@np.array([desired_distance,0.]))
        # A single noisy pose must not turn a nearly parked robot sideways again.
        # Keep the heading phase through brief position spikes, but reacquire
        # position after sustained drift or a clearly displaced target.
        if not parking:
            self.aligning=False
            self.alignment_drift_for=0.
        elif self.aligning:
            self.alignment_drift_for=self.alignment_drift_for+dt if alignment_error>.04 else 0.
            if self.alignment_drift_for>=.3 or alignment_error>.06:
                self.aligning=False
                self.settled_for=0.
        elif alignment_error<.025:
            self.aligning=True
            self.alignment_drift_for=0.
        # Controller hold thresholds stay inside the independent 5 cm / 5 deg score.
        if parking and not self.turn_staging and self.settled_for>=1 and final_error<.04 and abs(psi)<math.radians(3):
            self.completed=True
            self.state,self.reason="COMPLETE","Estimated pose settled for 1 s"
            self.last_command[:]=0
            return [0.,0.]
        if parking and abs(self.distance-desired_distance)<.001 and self.aligning:
            v = 0
            w = c.kp_heading*psi
            self.state,self.reason = "ALIGN","Matching leader heading"
            if abs(psi)<math.radians(2):
                w = 0
                self.settled_for = self.settled_for+dt if not self.turn_staging and final_error<.04 else 0.
                if self.settled_for>=1:
                    self.completed=True
                    self.state,self.reason = "COMPLETE","Estimated pose settled for 1 s"
            else:
                self.settled_for=0
        else:
            # Reduce translation continuously while turning; retain final heading alignment.
            if parking:
                if self.staged_approach and not self.turn_staging and not routing and abs(psi)<math.radians(25) and abs(lateral)<.05:
                    # After creating turn room, finish along the leader axis;
                    # do not chase the bearing of a tiny, noisy position error.
                    v=c.kp_distance*(longitudinal-c.park_distance)
                    w=c.kp_heading*psi + (2*lateral*math.copysign(1,v) if abs(v)>.005 else 0.)
                else:
                    bearing=math.atan2(e[1],e[0])
                    reverse=(not routing or self.turn_staging) and np.linalg.norm(e)<(.15 if self.turn_staging else .08) and abs(bearing)>math.pi/2
                    heading=wrap(bearing-(math.pi if reverse else 0))
                    v=c.kp_distance*np.linalg.norm(e)*max(0,math.cos(heading))*(-1 if reverse else 1)
                    w=c.kp_heading*heading
            else:
                v,w=self.pursue(tracker.x,va)
            self.settled_for=0
        if age>.15 and not self.completed:
            self.state,self.reason="PREDICT","Odometry + UWB; vision unavailable"
            limit=min(limit,(.08 if maneuvering else .05) if parking and t-tracker.last_directional_uwb<.5 else .035)
        if parking and t-self.park_started>30 and self.state!="COMPLETE":
            return self.stop("Parking exceeded 30 s")
        # ToF proximity overrides approach speed even when the return is unassociated.
        clearance=min([z for z,stamp in tof if z is not None and t-stamp<.2]+[99])
        if v>0:
            v=min(v,max(0,(clearance-.055)*1.0))
        return self.wheel_command(v,w,limit,dt,(tracker.x,telemetry) if parking and self.staged_approach else None)

    def approach_clearance(self):
        c=self.cfg
        return max(c.park_distance+.12,math.hypot(c.footprint_length,c.footprint_width)+.06)

    def pursue(self,pose,leader_v):
        """Steer toward the leader; do not retreat to enforce a cruising gap."""
        c=self.cfg
        x,y,psi=pose
        distance=math.hypot(x,y)
        heading=math.atan2(y,x)
        clearance=self.approach_clearance()
        self.distance=clearance
        self.target=(np.array([x,y])*max(0,1-clearance/max(distance,1e-9))).tolist()
        feed=max(0,leader_v*math.cos(psi-heading))
        v=(feed+c.kp_distance*max(0,distance-clearance-.08))*max(0,math.cos(heading))
        v=min(v,max(0,distance-clearance))
        return v,c.kp_heading*heading

    def recover(self,dt,tracker,tof,t,leader_v):
        """Use the fused UWB/odometry pose to regain a view of any shell tag."""
        c=self.cfg
        x,y,psi=tracker.x
        p=np.array([x,y])
        distance=float(np.linalg.norm(p))
        v,w=self.pursue(tracker.x,leader_v)
        heading=math.atan2(y,x)
        # Preserve a coarse standoff when vision is unavailable, on any face.
        stand_off=max(self.approach_clearance(),.45)
        self.distance=stand_off
        self.target=(p*max(0,1-stand_off/max(distance,1e-9))).tolist()
        v=min(v,max(0,distance-stand_off)*c.kp_distance)
        # Never use this coarse range-guided maneuver to close the final 10 cm.
        toward=p/max(distance,1e-9)
        if v>0 and toward[0]>0:
            v=min(v,max(0,distance-(c.footprint_length+.12))/toward[0])
        clearance=min([z for z,stamp in tof if z is not None and t-stamp<.2]+[99])
        v=min(v,max(0,clearance-.08))
        fresh_uwb=t-tracker.last_directional_uwb<.5
        self.state='UWB_ALIGN' if abs(heading)>.35 else 'UWB_FOLLOW'
        self.reason='UWB + encoders: seeking any AprilTag'
        if t-tracker.last_vision<=.15:
            self.reason='Aligning behind leader before parking'
        if not fresh_uwb:
            self.state,self.reason='PREDICT','Encoders only: waiting for visual or UWB updates'
        return self.wheel_command(v,w,min(c.max_wheel_speed,.08 if fresh_uwb else .035),dt)

    def wheel_command(self,v,w,limit,dt,parking_context=None):
        c=self.cfg
        turn_limit=min(2.,5*c.max_wheel_speed)
        w=float(np.clip(w,-turn_limit,turn_limit))
        wheels=np.array([v-c.track*w/2,v+c.track*w/2])
        wheels*=min(1,limit/max(np.max(np.abs(wheels)),1e-9))
        if parking_context is not None:
            guarded=parking_wheel_guard(parking_context[0],wheels,self.last_command,parking_context[1],c,limit)
            if not np.allclose(guarded,wheels):
                self.parking_interventions+=1
                self.reason='Adjusting parking turn for footprint clearance'
            wheels=guarded
        acceleration=max(.2,2*limit)
        wheels=self.last_command+np.clip(wheels-self.last_command,-acceleration*dt,acceleration*dt)
        self.last_command=wheels
        return wheels.tolist()
