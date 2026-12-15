"""Route the follower behind a moving leader and regulate the final bumper gap."""
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
import math
import sys

import numpy as np

from navigation import Navigator, Pose, FRAME_MAX_AGE, ODOM_MAX_AGE, wrap
from front_tof import qualified_range, rear_surface_ranges, sensor_pair, OBSTACLE_MM

# Use the same visibility-graph and footprint checks as the project simulator.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulator"))
from planning import parking_guide, alignment_clearance
from model import rotation


@dataclass(frozen=True)
class DockReference:
    stamp: float
    origin: Pose
    gap: float
    yaw: float
    lateral: float
    raw_rear_world: np.ndarray


class ConvoyNavigator(Navigator):
    def __init__(self, geometry, tuning, layout):
        self.layout = layout
        self.rear_ids = {int(tag) for tag, mount in layout["mounts"].items()
                         if abs(abs(mount["normal_deg"])-180)<1}
        self.leader_moving = lambda now: None
        self.length = layout["length_mm"]/1000
        self.width = layout["width_mm"]/1000
        self.front_offset = layout["axle_to_front_bumper_mm"]/1000
        self.goal_gap = layout["target_gap_mm"]/1000
        self.cfg = SimpleNamespace(footprint_length=self.length, footprint_width=self.width)
        super().__init__(geometry,tuning)

    def reset(self, now=None):
        super().reset(now)
        self.history_a = deque()
        self.diagnostics = {}
        self.hold_since = None
        self.at_goal = False
        self.locked = False
        self.waypoint_capture = None
        self.dock_reference = None

    def pause(self, now):
        super().pause(now)
        self.history_a.clear()
        self.locked = False
        self.wait("WAIT_VIDEO")

    def wait(self, state, *, keep_dock=False):
        if not keep_dock:
            self.dock_reference = None
        self.target_xy = self.waypoint_capture = None
        self.state = state
        self.hold_since = None
        self.at_goal = False
        self.diagnostics.pop("waypoint_m", None)
        return None

    def dock_by_range(self, now, records, packet_age, tags=()):
        ref = self.dock_reference
        origin, yaw_at_lock = ref.origin, ref.yaw
        travel = rotation(-math.radians(origin.heading_deg)) @ np.array(
            [self.pose.x_m-origin.x_m,self.pose.y_m-origin.y_m])
        axis = rotation(yaw_at_lock)[:,0]
        yaw = wrap(yaw_at_lock-math.radians(self.pose.heading_deg-origin.heading_deg))
        expected = ref.gap-float(travel@axis)+self.front_offset*(math.cos(yaw_at_lock)-math.cos(yaw))
        lateral = ref.lateral+float(travel@np.array([-axis[1],axis[0]]))
        advance = float(travel@axis)
        allowance = min(.14, max(0.,ref.gap-self.goal_gap))
        self.waypoint_capture = self.target_xy = None
        self.diagnostics = dict(tags=list(tags), desired_gap_m=self.goal_gap, lateral_m=lateral,
            remaining_forward_m=max(0.,allowance-advance), reference_age_s=now-ref.stamp)
        if (not 0 <= now-ref.stamp <= 7 or np.linalg.norm(travel)>.14 or abs(lateral)>.025
                or abs(yaw)>math.radians(10) or self.leader_moving(now)):
            return self.wait("WAIT_TAG")
        samples = sensor_pair(records)
        ranges = [qualified_range(s,packet_age)[0] for s in samples]
        if None in ranges:
            return self.wait("WAIT_DUAL_TOF",keep_dock=True)
        surface_angle = math.atan2(ranges[0]-ranges[1],self.layout["tof_spacing_mm"])
        surface_yaw = self.geometry.camera_bearing_sign*surface_angle
        gap = ((sum(ranges)/2000-self.layout["tof_behind_bumper_mm"]/1000)*math.cos(surface_angle)
               - self.layout["rear_tof_surface_inset_mm"]/1000)
        self.diagnostics.update(gap_m=gap,heading_deg=math.degrees(surface_angle))
        if (abs(gap-expected)>.018 or abs(surface_yaw-yaw)>math.radians(7)
                or abs(surface_yaw)>math.radians(10) or gap<self.goal_gap-.01):
            return self.wait("CHECK_REAR_SURFACE")
        self.diagnostics["tof_matched"] = True
        error = gap-self.goal_gap
        if abs(surface_yaw)>math.radians(4):
            self.hold_since=None
            self.state="TOF_ALIGN"
            return self.turn(surface_yaw)
        # Brake early enough to account for the ages of both echoes and wheel motion.
        age = packet_age+max(s["age_ms"] for s in samples)/1000
        if error > .005+max(0.,self.instant_speed)*(age+.15):
            if advance>=allowance:
                return self.wait("DOCK_TRAVEL_LIMIT")
            self.hold_since=None
            self.state="TOF_DOCK"
            return 30,30
        self.state="SETTLING"
        if error>.008 or not self._stationary():
            self.hold_since=None
        elif self.hold_since is None:
            self.hold_since=now
        elif now-self.hold_since>=1:
            self.state="PARKED"
        return None

    def continue_waypoint(self, now, readings):
        if self.waypoint_capture is not None:
            stamp, origin = self.waypoint_capture
            point = rotation(-math.radians(self.pose.heading_deg)) @ (
                np.asarray(self.target_xy) - [self.pose.x_m, self.pose.y_m])
            travel = math.hypot(self.pose.x_m-origin.x_m, self.pose.y_m-origin.y_m)
            if (0 <= now-stamp < .75 and travel < .06
                    and abs(self.pose.heading_deg-origin.heading_deg) < 20
                    and all(v is not None and v > 210 for v in readings)
                    and np.linalg.norm(point) > .02 and point[0] >= 0):
                self.state = "TRACK_LAST_WAYPOINT"
                self.diagnostics = dict(tags=[], waypoint_age_ms=round(1000*(now-stamp)),
                    waypoint_m=[float(point[0]), self.geometry.camera_bearing_sign*float(point[1])])
                return self.drive_to(point, False)
        self.history_a.clear()
        self.locked = False
        self.diagnostics = {}
        return self.wait("WAIT_TAG")

    def drive_to(self, point, near):
        distance = float(np.linalg.norm(point))
        bearing = math.atan2(point[1],point[0])
        # Reverse a small overshoot instead of turning 180 degrees near the leader.
        reverse = near and point[0] < 0 and abs(point[1]) < .018
        if reverse:
            bearing = wrap(bearing-math.pi)
        if abs(bearing) > math.radians(24):
            return self.turn(bearing)
        drive = min(self.tuning.approach_duty*100, 30+60*distance)
        if reverse:
            drive = -drive
        steer = min(20,max(-20,math.degrees(bearing)*.8))
        return round(drive+steer), round(drive-steer)

    def turn(self, angle):
        duty = min(46, max(30, 100*self.tuning.yaw_kp*abs(angle)))
        direction = round(math.copysign(duty,angle))
        return direction,-direction

    def rear_ranges(self, gap, yaw, lateral, rear_view, records, age):
        # Each parallel beam intersects A's tilted rear surface from its own origin.
        cosine = max(.2,math.cos(yaw))
        inset = self.layout["rear_tof_surface_inset_mm"]/1000
        recess = self.layout["tof_behind_bumper_mm"]/1000
        half_spacing = self.layout["tof_spacing_mm"]/2000
        mid = (gap+inset)/cosine + recess
        delta = self.geometry.camera_bearing_sign * math.tan(yaw) * half_spacing
        expected = [mid+delta, mid-delta]
        corridor = rear_view and abs(lateral)<.045 and abs(yaw)<math.radians(16)
        readings = [qualified_range(s,age)[0] for s in sensor_pair(records)]
        readings,checked = rear_surface_ranges(records,age,readings,expected,
            corridor and abs(yaw)<math.radians(8) and abs(lateral)<.025)
        matched = corridor and all(v is not None and abs(v/1000-p)<.04 for v,p in zip(readings,expected))
        return readings,checked,matched

    def command(self, now, picture, records, packet_age):
        obs = picture.observation if picture is not None else None
        tag = picture.pose if picture is not None else None
        if self.odom_time is None or not 0 <= now-self.odom_time < ODOM_MAX_AGE:
            return self.wait("WAIT_ENCODERS")
        if obs is None or not 0 <= now-obs.captured_at < FRAME_MAX_AGE:
            if self.dock_reference is not None:
                return self.dock_by_range(now,records,packet_age)
            # A frame can age out between controller ticks and the next exposure.
            # Stop now; check continuity between actual captures when the next arrives.
            brief = obs is not None and FRAME_MAX_AGE <= now-obs.captured_at < .65
            if not brief:
                self.history_a.clear()
            self.locked = False
            return self.wait("WAIT_TAG",keep_dock=brief)
        if tag is None:
            if self.dock_reference is not None:
                return self.dock_by_range(now,records,packet_age)
            readings = [qualified_range(r,packet_age)[0] for r in sensor_pair(records)]
            return self.continue_waypoint(now, readings)
        self.waypoint_capture = self.target_xy = None
        capture = self._capture_pose(obs.captured_at)
        if capture is None:
            return self.wait("WAIT_ENCODERS")
        sign = self.geometry.camera_bearing_sign
        raw_rear_world = np.array(capture.project(self.geometry.camera_forward_m+tag.depth_m,
                  self.geometry.camera_right_m+sign*float(tag.tvec[0,0])))
        if self.dock_reference is not None and set(tag.tag_ids)<=self.rear_ids and tag.tag_ids:
            ref = self.dock_reference
            heading = math.radians(ref.origin.heading_deg)+ref.yaw
            forward, side = rotation(-heading) @ (raw_rear_world-ref.raw_rear_world)
            # Both fits report the rear midpoint. Compare raw fits in the same
            # frame, since the local ruler correction applies only to both tags.
            if abs(forward)>.018 or abs(side)>.025:
                if len(tag.tag_ids)==1:
                    self.history_a.clear()
                    return self.wait("CHECK_REAR_SURFACE")
                self.dock_reference = None  # Both tags can place a new target.
            elif len(tag.tag_ids)==1:
                return self.dock_by_range(now,records,packet_age,tag.tag_ids)
            elif abs(wrap(math.radians(capture.heading_deg+sign*tag.yaw_deg)-heading))>math.radians(12):
                self.dock_reference = None
        depth = tag.depth_m + getattr(tag, "reference_forward_m", 0.)
        rear_world = np.array(capture.project(self.geometry.camera_forward_m+depth,
                  self.geometry.camera_right_m+sign*float(tag.tvec[0,0])))
        leader_heading = math.radians(capture.heading_deg + sign*tag.yaw_deg)
        if self.history_a and (obs.captured_at < self.history_a[-1][0] or
                              obs.captured_at-self.history_a[-1][0] >= FRAME_MAX_AGE):
            self.history_a.clear()
            self.locked = False
        if not self.history_a or obs.captured_at > self.history_a[-1][0]:
            self.history_a.append((obs.captured_at,rear_world,leader_heading))
        while len(self.history_a)>2 and obs.captured_at-self.history_a[1][0] > .55:
            self.history_a.popleft()
        if len(self.history_a)<2:
            return self.wait("ACQUIRING",keep_dock=self.rear_ids.issubset(tag.tag_ids))
        still = (not self.leader_moving(now) and obs.captured_at-self.history_a[0][0] >= .45 and
                 all(np.linalg.norm(p-rear_world)<.018 and abs(wrap(h-leader_heading))<math.radians(5)
                     for _,p,h in self.history_a))
        if self.dock_reference is not None and not still and set(tag.tag_ids)==self.rear_ids:
            return self.dock_by_range(now,records,packet_age,tag.tag_ids)
        yaw_b = math.radians(self.pose.heading_deg)
        rear = rotation(-yaw_b) @ (rear_world-[self.pose.x_m,self.pose.y_m])
        yaw = wrap(leader_heading-yaw_b)
        axis = rotation(yaw)[:,0]
        bumper = rear - axis*(self.layout["rear_tag_to_rear_bumper_mm"]/1000)
        center = bumper + axis*self.length/2
        center_b = np.array([self.front_offset-self.length/2,0.])
        rel = np.array([*(center-center_b),yaw])
        behind = rotation(-yaw) @ (-bumper)
        lateral = float(behind[1])
        # B front bumper projected on A's longitudinal axis.
        gap = float(-behind[0]-self.front_offset*math.cos(yaw))
        surface_inset = self.layout["rear_tof_surface_inset_mm"]/1000
        rear_view = bool(set(tag.tag_ids) & self.rear_ids)
        corridor = rear_view and abs(lateral)<.045 and abs(yaw)<math.radians(16)
        readings, paired_check, matched = self.rear_ranges(gap,yaw,lateral,rear_view,records,packet_age)
        self.diagnostics = dict(tags=list(tag.tag_ids), gap_m=gap, lateral_m=lateral,
            heading_deg=math.degrees(sign*yaw), desired_gap_m=self.goal_gap, stationary=still,
            tof_matched=matched, tof_pair_check=paired_check, yaw_reliable=tag.yaw_reliable)
        # An unexpected near return always cuts the drive. Only two qualified
        # rear-plate returns can authorize close approach inside the old guard.
        if any(v is not None and v<=OBSTACLE_MM for v in readings) and not matched:
            return self.wait("FRONT_BLOCKED")
        if matched:
            left,right = readings
            surface_yaw = math.atan2(left-right,self.layout["tof_spacing_mm"])
            if abs(wrap(sign*surface_yaw-yaw))>math.radians(12):
                return self.wait("CHECK_REAR_SURFACE")
            gap = ((left+right)/2000 - self.layout["tof_behind_bumper_mm"]/1000)*math.cos(surface_yaw) - surface_inset
            yaw = sign*surface_yaw
            self.diagnostics.update(gap_m=gap, heading_deg=math.degrees(surface_yaw))
        if (still and matched and self.rear_ids.issubset(tag.tag_ids) and abs(lateral)<.020
                and abs(yaw)<math.radians(6) and self.goal_gap<=gap<=.23):
            if self.dock_reference is None or obs.captured_at>self.dock_reference.stamp:
                self.dock_reference = DockReference(obs.captured_at,self.pose,gap,yaw,lateral,raw_rear_world)
        elif not (rear_view and still and abs(lateral)<.025 and abs(yaw)<math.radians(8)):
            self.dock_reference = None
        # While A moves, leave space to react. Only tighten the gap after a
        # stationary window measured in B's odometry frame.
        goal = self.goal_gap if still else max(.27,self.goal_gap)
        self.diagnostics["desired_gap_m"] = goal
        if not still and corridor and gap < goal:
            return self.wait("FOLLOW_HOLD")
        # Straighten before entering the narrow dual-beam corridor. A small
        # final lateral correction can otherwise tip the camera off the plate.
        if (still and rear_view and tag.yaw_reliable and .14 < gap < .30
                and abs(lateral)<.045 and abs(yaw)>math.radians(5)
                and any(v is not None for v in readings)
                and all(v is None or v>OBSTACLE_MM for v in readings)
                and alignment_clearance(rel,self.cfg)>.025):
            self.state="ALIGN_APPROACH"
            self.hold_since=None
            return self.turn(yaw)
        if (gap < .19 and not matched and self.goal_gap < .16 and rear_view
                and abs(lateral)<.060 and abs(yaw)<math.radians(24)):
            return self.wait("WAIT_DUAL_TOF",keep_dock=corridor and still)
        if not tag.yaw_reliable and not matched:
            # A square viewed head-on can have ambiguous yaw. Coarse approach
            # on a rear face, or a large frontal side tag at a distance, can guide a waypoint.
            side_coarse = (not rear_view and getattr(tag, "coarse_frontal", False)
                           and np.linalg.norm(rear) > .35)
            if not side_coarse and (not rear_view or abs(tag.yaw_deg)>12):
                return self.wait("WAIT_HEADING")
            if gap < .19 and not corridor:
                return self.wait("WAIT_HEADING")
        tolerance = .025 if self.at_goal else .014
        close = abs(gap-goal)<tolerance and abs(lateral)<(.034 if self.at_goal else .025)
        if close:
            if abs(yaw)>math.radians(5 if self.at_goal else 3):
                if alignment_clearance(rel,self.cfg)<.012:
                    return self.wait("TURN_CLEARANCE")
                self.state="ALIGN"
                self.at_goal=False
                self.hold_since=None
                return self.turn(yaw)
            if still:
                if not self._stationary():
                    self.hold_since = None
                elif self.hold_since is None:
                    self.hold_since = now
                self.at_goal=True
                self.state = "PARKED" if self.hold_since is not None and now-self.hold_since>=1 else "SETTLING"
            else:
                self.state="FOLLOW_HOLD"
                self.hold_since=None
            return None
        self.hold_since=None
        self.at_goal=False
        # Approach a point on the rear centerline before the final straight.
        if abs(lateral)>.045 or abs(yaw)>math.radians(24):
            self.locked = False
        if abs(lateral)<.025 and abs(yaw)<math.radians(15):
            self.locked = True
        stage = not self.locked and gap < goal+.35 and abs(lateral)>.025
        destination_gap = goal + (.17 if stage else 0.)
        waypoint, detour = parking_guide(rel,self.cfg,self.length+destination_gap)
        point = np.asarray(waypoint)+center_b
        if matched and not stage and not detour and abs(lateral)<.025:
            point = np.array([gap-goal,0.])
        if not np.any(waypoint) and detour:
            return self.wait("NO_PATH")
        self.diagnostics["waypoint_m"] = [float(point[0]), sign*float(point[1])]
        self.target_xy = self.pose.project(*point)
        self.state="ROUTE_AROUND" if detour else "STAGE" if stage else "DOCK" if still else "FOLLOW"
        if np.linalg.norm(point)<.012:
            self.state="ALIGN"
            return self.turn(yaw) if abs(yaw)>math.radians(3) else None
        if alignment_clearance(rel, self.cfg) > .25:
            self.waypoint_capture = (obs.captured_at, capture)
        return self.drive_to(point, still and not detour)

