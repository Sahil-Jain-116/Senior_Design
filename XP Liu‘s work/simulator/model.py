"""Deterministic planar plant and sensor models. SI units throughout."""
from dataclasses import dataclass, asdict
import math
import numpy as np


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def rotation(a):
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])


@dataclass
class Config:
    seed: int = 55
    random_start: bool = False
    start_seed: int = 55
    path_seed: int = 55
    scenario: str = "straight"
    policy: str = "predict"
    drive_distance: float = .75
    park_gap: float = .10
    shell_length: float = .16
    shell_width: float = .14
    footprint_length: float = .20
    footprint_width: float = .20
    track: float = .15
    wheel_diameter: float = .065
    encoder_counts: int = 1440
    uwb_baseline: float = .14
    tof_baseline: float = .10
    plate_width: float = .16
    camera_fov: float = 70
    camera_offset: float = 0
    tag_width: float = .16
    camera_range: float = 2.5
    camera_sigma: float = .006
    camera_angle_sigma: float = 1
    camera_bias: float = 0
    camera_hz: float = 20
    camera_delay: float = .06
    camera_drop: float = .02
    uwb_sigma: float = .03
    uwb_bias: float = 0
    uwb_hz: float = 10
    uwb_delay: float = .04
    uwb_drop: float = .02
    uwb_nlos_bias: float = .20
    uwb_links: int = 15
    tof_sigma: float = .003
    tof_bias: float = 0
    tof_hz: float = 30
    tof_delay: float = .02
    tof_drop: float = .01
    encoder_sigma: float = .001
    encoder_scale: float = 0
    encoder_hz: float = 50
    encoder_delay: float = .02
    encoder_drop: float = 0
    slip: float = 0
    wifi_delay: float = .02
    wifi_drop: float = 0
    motor_tau: float = .10
    max_wheel_speed: float = .10
    leader_speed: float = .06
    gamepad_deadzone: float = .15
    gamepad_turn_rate: float = .5
    gamepad_slot: int = 0
    drive_time: float = 16
    initial_lateral: float = .06
    initial_yaw: float = 5
    kp_distance: float = .8
    kp_heading: float = 2.5
    lookahead: float = .12
    # Encoder-only limit when both vision and accepted UWB guidance are absent.
    prediction_timeout: float = 5.0
    uncertainty_limit: float = .18
    fault_start: float = 6
    fault_duration: float = .8

    @property
    def park_distance(self):
        return self.shell_length + self.park_gap

    def validate(self):
        if self.scenario not in {"keyboard", "random_path", "gamepad", "straight", "arc", "s_curve", "stop_go", "occlusion", "nlos", "obstacle", "wifi"}:
            raise ValueError("Unknown scenario")
        if type(self.random_start) is not bool:
            raise ValueError('random_start must be boolean')
        if any(type(s) is not int or not 0<=s<10000000 for s in (self.start_seed,self.path_seed)):
            raise ValueError('Demo seeds must be integers from 0 to 9999999')
        if self.policy not in {"predict", "strict"}:
            raise ValueError("Unknown loss policy")
        if not 0<=self.gamepad_deadzone<=.5 or not 0<self.gamepad_turn_rate<=2:
            raise ValueError('Gamepad dead zone must be 0..0.5 and turn rate >0..2 rad/s')
        if not isinstance(self.gamepad_slot,int) or not 0<=self.gamepad_slot<=3:
            raise ValueError('Gamepad slot must be an integer from 0 to 3')
        for k, v in asdict(self).items():
            if isinstance(v, (float, int)) and (not math.isfinite(v) or abs(v) > 1e7):
                raise ValueError(f"Invalid {k}")
        for k in ("camera_drop", "uwb_drop", "tof_drop", "encoder_drop", "wifi_drop"):
            if not 0 <= getattr(self, k) <= 1:
                raise ValueError(f"{k} must be between 0 and 1")
        for k in ("camera_hz", "uwb_hz", "tof_hz", "encoder_hz"):
            if not 1 <= getattr(self, k) <= 50:
                raise ValueError(f"{k} must be between 1 and 50 Hz (simulation tick limit)")
        for k in ("camera_delay", "uwb_delay", "tof_delay", "encoder_delay", "wifi_delay"):
            if not 0 <= getattr(self, k) <= .8:
                raise ValueError(f"{k} must be between 0 and 0.8 s")
        for k in ("camera_sigma", "camera_angle_sigma", "uwb_sigma", "tof_sigma", "encoder_sigma", "uwb_nlos_bias", "slip", "fault_duration"):
            if getattr(self, k) < 0:
                raise ValueError(f"{k} cannot be negative")
        for k in ("shell_length", "shell_width", "footprint_length", "footprint_width", "track", "wheel_diameter", "uwb_baseline", "tof_baseline", "plate_width", "park_gap", "drive_distance", "motor_tau", "max_wheel_speed", "leader_speed", "drive_time", "lookahead", "kp_distance", "kp_heading", "prediction_timeout", "uncertainty_limit", "camera_range", "tag_width"):
            if getattr(self, k) <= 0:
                raise ValueError(f"{k} must be positive")
        if not 5 <= self.camera_fov <= 170 or not 16 <= self.encoder_counts <= 100000:
            raise ValueError("Invalid camera FOV or encoder counts")
        if not isinstance(self.uwb_links,int) or not 0 <= self.uwb_links <= 15:
            raise ValueError("UWB link mask must be 0..15")
        if self.footprint_length < self.shell_length or self.footprint_width < self.shell_width:
            raise ValueError("Collision footprint must contain the shell")
        if self.park_distance <= self.footprint_length + .01:
            raise ValueError("Parking target overlaps the collision footprint")
        if self.drive_distance < self.park_distance:
            raise ValueError("Cruise distance must be at least the parking distance")
        if not isinstance(self.seed,int) or self.seed < 0 or not isinstance(self.encoder_counts,int):
            raise ValueError("Seed and encoder counts must be nonnegative integers")
        if not 0 <= self.slip <= .8 or not -.5 <= self.encoder_scale <= .5:
            raise ValueError("Slip must be 0..0.8; encoder scale error must be -0.5..0.5")
        if self.fault_start<0 or self.drive_time>90 or self.max_wheel_speed>1:
            raise ValueError("Fault time >=0, drive time <=90 s and wheel speed <=1 m/s required")
        return self


@dataclass
class Robot:
    x: float
    y: float
    yaw: float
    left: float = 0
    right: float = 0
    wheel_l: float = 0
    wheel_r: float = 0

    def step(self, command, cfg, dt, slip):
        alpha = 1 - math.exp(-dt / cfg.motor_tau)
        self.left += alpha * (command[0] - self.left)
        self.right += alpha * (command[1] - self.right)
        self.wheel_l += self.left * dt
        self.wheel_r += self.right * dt
        vl, vr = self.left * (1 - slip), self.right * (1 + slip * .5)
        v, w = (vl + vr) / 2, (vr - vl) / cfg.track
        mid = self.yaw + .5 * w * dt
        self.x += v * math.cos(mid) * dt
        self.y += v * math.sin(mid) * dt
        self.yaw = wrap(self.yaw + w * dt)

    def pose(self):
        return [self.x, self.y, self.yaw]


def relative(leader, follower):
    xy = rotation(-follower.yaw) @ np.array([leader.x-follower.x, leader.y-follower.y])
    return np.array([*xy, wrap(leader.yaw-follower.yaw)])


def uwb_range(state, a_side, b_side, baseline):
    a = np.array(state[:2]) + rotation(state[2]) @ np.array([0, a_side * baseline / 2])
    b = np.array([0, b_side * baseline / 2])
    return float(np.linalg.norm(a-b))


def segment_hit(origin, direction, p, q):
    matrix = np.column_stack((direction, -(q-p)))
    if abs(np.linalg.det(matrix)) < 1e-9:
        return None
    t, u = np.linalg.solve(matrix, p-origin)
    return float(t) if t >= 0 and 0 <= u <= 1 else None


def plate_range(state, side, cfg):
    """Finite rear plate, sampled 18-degree cone; no target identity output."""
    r = rotation(state[2])
    p = np.array(state[:2]) + r @ np.array([-cfg.shell_length/2, -cfg.plate_width/2])
    q = np.array(state[:2]) + r @ np.array([-cfg.shell_length/2, cfg.plate_width/2])
    origin = np.array([cfg.shell_length/2, side*cfg.tof_baseline/2])
    values = [segment_hit(origin, np.array([math.cos(a), math.sin(a)]), p, q)
              for a in np.linspace(-math.radians(9), math.radians(9), 5)]
    valid = [v for v in values if v is not None and .001 <= v <= 1.2]
    return min(valid) if valid else None


def visible_tag(state,cfg):
    """Known mounts on four shell faces; require a facing, fully visible tag."""
    camera=np.array([cfg.camera_offset,0])
    mounts=[('rear',[-cfg.shell_length/2,0],math.pi),
            ('front',[cfg.shell_length/2,0],0.),
            ('left',[0,cfg.shell_width/2],math.pi/2),
            ('right',[0,-cfg.shell_width/2],-math.pi/2)]
    choices=[]
    for name,offset,normal in mounts:
        tag=np.array(state[:2])+rotation(state[2])@np.array(offset)
        direction=tag-camera
        incidence=abs(wrap(state[2]+normal-math.atan2(-direction[1],-direction[0])))
        if np.linalg.norm(direction)>cfg.camera_range or incidence>=math.radians(75):
            continue
        tangent=rotation(state[2]+normal)@np.array([0,cfg.tag_width/2])
        edges=[tag+side*tangent-camera for side in (-1,1)]
        if all(e[0]>.04 and abs(math.atan2(e[1],e[0]))<math.radians(cfg.camera_fov/2) for e in edges):
            choices.append((incidence,name))
    return min(choices)[1] if choices else None


def tag_visible(state,cfg):
    return visible_tag(state,cfg) is not None


def rectangle(pose, length, width):
    return np.array(pose[:2]) + np.array([[length/2,width/2],[-length/2,width/2],[-length/2,-width/2],[length/2,-width/2]]) @ rotation(pose[2]).T


def overlap(a, b):
    for poly in (a, b):
        for p, q in zip(poly, np.roll(poly, -1, axis=0)):
            edge = q-p
            axis = np.array([-edge[1], edge[0]])
            pa, pb = a @ axis, b @ axis
            if pa.max() < pb.min() or pb.max() < pa.min():
                return False
    return True
