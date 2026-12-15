"""Exercise the camera wire format, clock mapping and pose with an actual encoded tag."""
import io
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cv2
import numpy as np
from camera import Camera, CameraSettings
from station import arguments
from vision import Frame, Intrinsics, PoseEstimator, read_mjpeg_frame


class CameraTests(unittest.TestCase):
    def run_camera_frame(self, sensor_image, flags=()):
        args = arguments(["--bot", "127.0.0.1", "--camera", "127.0.0.2", *flags])
        estimator = PoseEstimator(Intrinsics.load(None))
        camera = Camera(str(args.camera), args.stream_port, estimator,
                        rotate=args.rotate180, flip_vertical=not args.native_video)
        ok, jpeg = cv2.imencode(".jpg", sensor_image)
        self.assertTrue(ok)
        now = time.monotonic()
        frame = Frame("camera", 1, 1, 1000, jpeg.tobytes(), now)
        camera.settings.clock_samples = (("camera", 1000, now - .005, now),)

        def one_frame():
            camera.closed.set()
            return frame, "", 12.

        with (patch.object(camera.settings, "start"), patch.object(camera.stream, "start"),
              patch.object(camera.stream, "snapshot", side_effect=one_frame)):
            camera.run()
        self.assertIsNotNone(camera.picture, camera.error)
        return camera.picture

    def native_tag_row(self, ids):
        # Like the reported scene, the sensor can already decode this row;
        # only the operator's preview should reverse top and bottom.
        image = np.full((480, 640, 3), 255, np.uint8)
        image[420:460, 20:60] = (0, 0, 255)
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
        for x, tag_id in zip((226, 302, 386), ids):
            tag = cv2.aruco.generateImageMarker(dictionary, tag_id, 48)
            image[240:288, x:x+48] = cv2.cvtColor(tag, cv2.COLOR_GRAY2BGR)
        return image

    def test_native_tags_decode_with_outline_in_vertically_flipped_preview(self):
        picture = self.run_camera_frame(self.native_tag_row((0, 4, 3)))
        self.assertIsNotNone(picture.pose, picture.reason)
        points = picture.pose.corners
        np.testing.assert_allclose(points.mean(axis=0), [325.5, 215.5], atol=1.5)
        self.assertLess(picture.pose.tvec[1, 0], 0)
        self.assertAlmostEqual(picture.observation.bearing_deg, .51, delta=.15)
        self.assertAlmostEqual(picture.observation.depth_m, .08 * 616 / 48, delta=.04)
        np.testing.assert_allclose(picture.raw[40, 40], [0, 0, 255], atol=5)
        np.testing.assert_allclose(picture.preview[40, 40], [255, 0, 0], atol=5)
        # The middle tag's top edge at displayed row 192 is outlined only in
        # the preview. Its two neighbors and the calibration frame stay clean.
        green = np.all(picture.preview == [140, 240, 70], axis=2)
        self.assertGreater(np.count_nonzero(green[190:195, 307:345]), 35)
        self.assertFalse(green[:, 220:280].any())
        self.assertFalse(green[:, 380:440].any())
        self.assertFalse(np.all(picture.raw == [70, 240, 140], axis=2).any())

    def test_native_tag_row_requires_one_target_id(self):
        for row, reason in (((0, 2, 3), "Wrong ID"), ((4, 4, 3), "Duplicate target IDs")):
            with self.subTest(row=row):
                picture = self.run_camera_frame(self.native_tag_row(row))
                self.assertIsNone(picture.pose)
                self.assertIn(reason, picture.reason)
                self.assertIsNone(picture.observation.depth_m)

    def test_camera_orientation_matches_preview_calibration_and_tag_bearing(self):
        scene = np.full((480, 640, 3), 255, np.uint8)
        scene[20:60, 20:60] = (0, 0, 255)
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
        marker = cv2.aruco.generateImageMarker(dictionary, 4, 120)
        scene[70:190, 400:520] = cv2.cvtColor(marker, cv2.COLOR_GRAY2BGR)
        for flags, sensor_image in (([], cv2.flip(scene, 0)),
                                    (["--native-video"], scene),
                                    (["--rotate180"], cv2.rotate(scene, cv2.ROTATE_180))):
            with self.subTest(flags=flags):
                picture = self.run_camera_frame(sensor_image, flags)
                np.testing.assert_allclose(picture.raw[40, 40], [0, 0, 255], atol=5)
                np.testing.assert_allclose(picture.preview[40, 40], [255, 0, 0], atol=5)
                self.assertIsNotNone(picture.pose, picture.reason)
                self.assertLess(picture.pose.tvec[1, 0], 0.)
                self.assertGreater(picture.observation.bearing_deg, 10.)

    def test_pose_from_timestamped_mjpeg(self):
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
        tag = cv2.aruco.generateImageMarker(dictionary, 4, 160)
        image = np.full((480, 640), 255, np.uint8)
        image[160:320, 288:448] = tag
        ok, buffer = cv2.imencode(".jpg", image)
        self.assertTrue(ok)
        headers = ("--frame\r\nX-Boot-Id: abc123\r\nX-Session: 7\r\nX-Sequence: 12\r\n"
                   f"X-Capture-Ms: 4294967290\r\nContent-Length: {len(buffer)}\r\n\r\n")
        frame = read_mjpeg_frame(io.BytesIO(headers.encode() + buffer.tobytes()))
        self.assertEqual((frame.boot_id, frame.session, frame.seq), ("abc123", 7, 12))
        now = time.monotonic()
        camera = CameraSettings("camera")
        camera.clock_samples = (("abc123", 4, now - .040, now - .035),)
        self.assertAlmostEqual(camera.capture_time(frame), now - .053, places=3)
        camera.clock_samples = (("another-boot", 4, now - .04, now),)
        self.assertIsNone(camera.capture_time(frame))
        estimator = PoseEstimator(Intrinsics.load(None))
        pose, _, _, _ = estimator.process(cv2.imdecode(np.frombuffer(frame.jpeg, np.uint8), 1))
        self.assertIsNotNone(pose)
        self.assertGreater(pose.bearing_deg, 0.)
        self.assertAlmostEqual(pose.depth_m, .308, delta=.012)

    def test_other_ids_are_no_tag_observations(self):
        image = np.full((480, 640, 3), 255, np.uint8)
        wrong = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11), 9, 100)
        image[100:200, 100:200] = cv2.cvtColor(wrong, cv2.COLOR_GRAY2BGR)
        self.assertIsNone(PoseEstimator(Intrinsics.load(None)).process(image)[0])
