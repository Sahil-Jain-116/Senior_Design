# AprilTag calibration and pose interpretation

## What runs where

The ESP32-CAM captures JPEGs and serves HTTP/MJPEG. `examples/apriltag_preview.py` runs on the computer and uses OpenCV 4's ArUco detector with an AprilTag dictionary (default `tag36h11`). Select the dictionary that matches the printed tag. This does not run the standalone AprilRobotics detector or perform onboard localization.

For multiple cameras, run one reader per camera IP. Wi-Fi bandwidth, decoding, and detection costs add up. The firmware provides neither hardware synchronization nor an exposure timestamp synchronized across devices; do not treat arrivals from multiple cameras as simultaneous measurements.

## Collect an individual camera calibration

1. Select the final resolution (start with VGA 640 x 480). Keep the lens focus, sensor orientation, mirror/flip settings, and image geometry unchanged afterward.
2. Print a flat chessboard. `--cols 9 --rows 6` means **9 by 6 internal corners**, requiring 10 by 7 squares. Measure the square size; `--square-size` is in meters.
3. Save approximately 20 sharp views to a directory, covering the center and edges with different distances and tilts. Keep the entire board visible. Repeated identical or nearly front-facing views are poor calibration data.
4. Run `examples/calibrate.py` as shown in the README. At least 10 detected views are required. Inspect the aggregate and per-view reprojection errors; a low fit error alone does not prove an accurate calibration. Check held-out images and known distances.
5. Keep a separate calibration file per camera and resolution. The preview rejects mismatched image dimensions. It cannot automatically detect a different camera or changed focus/mirror settings.

Example snapshot capture while manually changing the board pose between commands:

```powershell
New-Item -ItemType Directory -Force output/calibration-views | Out-Null
Invoke-WebRequest "http://$cameraIp/capture" -OutFile output/calibration-views/view01.jpg
# Move/tilt the board, then save view02.jpg, view03.jpg, and so on.
```

Calibration JSON contains `image_size: [width, height]`, a 3 x 3 `camera_matrix`, OpenCV distortion coefficients in `dist_coeffs`, and per-view fit errors. The detector passes the distorted image corners and distortion coefficients together to `solvePnP`; it does not undistort twice.

## Measure the tag

`--tag-size` is the physical edge length between the corners defining the detected square, in **meters**. For the standard tag36h11 layout, measure the outer boundary of the black tag square; exclude the surrounding white margin. Use a ruler on the actual print, since printer scaling changes it. A 10% tag-size error produces roughly a 10% translation-scale error.

Keep a white margin around the tag, enough pixels across it, and sharp edges. Motion blur, glare, small tags, lens distortion, rolling shutter, and Wi-Fi delay all affect practical performance. More image resolution cannot compensate for a heavily blurred tag.

## Pose output and coordinate frames

The example uses `SOLVEPNP_IPPE_SQUARE` with OpenCV 4's canonical corner order. It reports:

- `id`, `corners_px`: detected tag identity and four image corners.
- `rvec_tag_to_camera`: Rodrigues rotation vector in radians.
- `tvec_tag_to_camera_m`: location of the tag origin in camera coordinates, in meters.
- `reprojection_rmse_px`: root-mean-square corner reprojection error, in pixels.

The tag origin is its center. Tag axes are X toward its canonical right edge, Y toward its canonical top edge, and Z out of the printed face. Camera axes are X right, Y down, Z forward. Given `R = cv2.Rodrigues(rvec)[0]`, a point transforms as:

```text
p_camera = R_camera_from_tag * p_tag + t_camera_from_tag
```

The camera position in the tag frame is `-R.T @ t`; the inverse rotation is `R.T`. The distance to the tag center is `norm(t)`, while `t[2]` is optical-axis depth.

A single planar square can have ambiguous pose solutions, especially near front-facing views. This simple example uses the solver's selected solution and rejects nonpositive depth. It does not track competing solutions, fuse multiple tags, or guarantee stable orientation. Reprojection error is a diagnostic, not a calibrated uncertainty estimate.

## From relative pose to robot/world localization

You need the known world pose of each tag and the fixed camera-to-robot mounting transform. With `T_A_B` meaning a transform that maps coordinates from frame B into frame A:

```text
T_world_camera = T_world_tag * inverse(T_camera_tag)
T_world_robot  = T_world_camera * T_camera_robot
```

For a fixed camera viewing tags on a robot, use the known camera world transform and tag-to-robot mounting transform instead. Those transforms, the tag map, synchronization, filtering, and robot control are not supplied here because the physical installation has not been specified or measured.

## References

- [OpenCV 4.12 ArUco detection and pose conventions](https://docs.opencv.org/4.12.0/d5/dae/tutorial_aruco_detection.html)
- [OpenCV solvePnP and IPPE square ordering](https://docs.opencv.org/4.12.0/d5/d1f/calib3d_solvePnP.html)
- [AprilRobotics AprilTag project and tag-size convention](https://github.com/AprilRobotics/apriltag)

The dependency is pinned to OpenCV 4.12 to keep this example's detector and corner-order assumptions reproducible. Physical AprilTag accuracy still requires validation on the actual camera, print, lighting, motion, and installation.
