"""Fit the M12 leader as one rigid body, using its rear tag midpoint as origin."""
import math
from types import SimpleNamespace

import cv2
import numpy as np

from vision import PoseEstimator, estimate_pose


class LeaderEstimator(PoseEstimator):
    def __init__(self, intrinsics, layout):
        super().__init__(intrinsics, size=layout["tag_edge_mm"] / 1000)
        self.reference = layout.get("rear_camera_reference")
        self.mounts = {}
        self.detected = {}
        for tag, mount in layout["mounts"].items():
            angle = math.radians(mount["normal_deg"])
            normal = np.array([math.sin(angle), 0., math.cos(angle)])
            across = np.array([-normal[2], 0., normal[0]]) * self.size / 2
            down = np.array([0., self.size / 2, 0.])
            reference_height = layout.get("rear_tag_center_height_mm", 0.)
            down_mm = reference_height-mount.get("height_mm",reference_height)
            center = np.array([mount["right_mm"], down_mm, mount["forward_mm"]]) / 1000
            points = np.array([center-across-down, center+across-down,
                               center+across+down, center-across+down])
            self.mounts[int(tag)] = (points, normal)

    def fit(self, seen, k, d):
        objects = np.vstack([self.mounts[tag][0] for tag in seen])
        pixels = np.vstack(list(seen.values()))
        # The single-face square fit supplies a physically facing initialization,
        # also for a planar pair of rear cards. Refine with every visible corner.
        largest = max(seen, key=lambda tag: cv2.contourArea(seen[tag].astype("float32")))
        seed = estimate_pose(seen[largest], self.size, k, d, self.max_reprojection)
        if seed is None:
            return None
        corners, normal = self.mounts[largest]
        tag_axes = np.column_stack(((corners[1]-corners[0])/self.size, [0.,-1.,0.], normal))
        rotation = cv2.Rodrigues(seed.rvec)[0] @ tag_axes.T
        origin = seed.tvec.reshape(3) - rotation @ corners.mean(axis=0)
        ok, rv, tv = cv2.solvePnP(objects, pixels, k, d, cv2.Rodrigues(rotation)[0],
                                  origin.reshape(3, 1), True, cv2.SOLVEPNP_ITERATIVE)
        if not ok:
            return None
        rotation = cv2.Rodrigues(rv)[0]
        t = tv.ravel()
        projected = cv2.projectPoints(objects, rv, tv, k, d)[0].reshape(-1,2)
        residual = np.linalg.norm(projected-pixels, axis=1)
        if (not np.isfinite(t).all() or not np.isfinite(residual).all() or
                not .035 < t[2] < 8 or max(residual) > self.max_reprojection or
                rotation[1,1] < .70):
            return None
        for tag in seen:
            corners, normal = self.mounts[tag]
            points = corners @ rotation.T + t
            if points[:,2].min() <= 0 or np.dot(rotation @ normal, points.mean(axis=0)) >= 0:
                return None
        face_vector = rotation @ self.mounts[largest][1]
        face_point = rotation @ self.mounts[largest][0].mean(axis=0) + t
        incidence = math.degrees(math.acos(np.clip(-float(face_vector @ face_point) /
                                                   np.linalg.norm(face_point), -1, 1)))
        return SimpleNamespace(coarse_frontal=seed.side_px>=32 and incidence<12, tag_ids=tuple(seen), outlines=seen, corners=seen[largest],
            rvec=rv, tvec=tv, depth_m=float(t[2]), range_m=float(np.linalg.norm(t)),
            bearing_deg=math.degrees(math.atan2(t[0],t[2])),
            yaw_deg=math.degrees(math.atan2(rotation[0,2],rotation[2,2])),
            yaw_reliable=len(seen)>1 or seed.yaw_reliable,
            reprojection_px=float(np.sqrt(np.mean(residual**2))))

    def process(self, image, *, display_flip_y=False):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        corners, ids, rejected = self.detector.detectMarkers(gray)
        reflect = display_flip_y
        if reflect and ids is None and len(rejected):
            corners, ids, _ = self.detector.detectMarkers(cv2.flip(gray,0))
            reflect = False
        k, d = self.intrinsics.scaled(image.shape[1], image.shape[0])
        seen = {}
        self.detected = seen
        for raw_id, raw in zip(ids.ravel() if ids is not None else [], corners):
            tag = int(raw_id)
            if tag not in self.mounts:
                continue
            if tag in seen:
                return None, "Duplicate leader ID", k, d
            p = raw.reshape(4,2).astype(float)
            if reflect:
                p = p[[3,2,1,0]]
                p[:,1] = gray.shape[0]-1-p[:,1]
            if (p.min()<1 or p[:,0].max()>gray.shape[1]-2 or p[:,1].max()>gray.shape[0]-2
                    or np.linalg.norm(p-np.roll(p,1,axis=0),axis=1).min()<self.min_side):
                continue
            seen[tag]=p
        pose = self.fit(seen,k,d) if seen else None
        if pose is not None:
            pose.reference_forward_m = self.reference_correction(pose, image.shape)
        return pose, "Leader fit" if pose else "Waiting for consistent leader tags", k, d

    def reference_correction(self, pose, shape):
        ref = self.reference
        if (not ref or self.intrinsics.calibrated or list(shape[1::-1]) != ref["image_size"]
                or not set(ref["tags"]).issubset(pose.tag_ids)):
            return 0.
        # Fade the single measured offset out away from its distance and view.
        proximity = max(0., 1-abs(pose.depth_m*1000-ref["raw_depth_mm"])/60)
        frontal = max(0., 1-abs(pose.yaw_deg)/12)
        centered = max(0., 1-abs(float(pose.tvec[0,0]))/.04)
        return (ref["bumper_gap_mm"]-ref["raw_bumper_gap_mm"])/1000 * proximity*frontal*centered

