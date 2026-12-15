"""Offline regression checks; no serial writes or physical positioning claims."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


class CameraPackageTests(unittest.TestCase):
    def run_detector(self, *args):
        result = subprocess.run([sys.executable, str(ROOT / 'examples/apriltag_preview.py'),
                                 '--headless', *map(str, args)], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_blank_image_has_no_tags(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'blank.png'
            cv2.imwrite(str(path), np.full((480, 640), 255, np.uint8))
            result = self.run_detector('--image', path)
            self.assertEqual(result['detections'], [])
            self.assertEqual(result['image_size'], [640, 480])

    def test_rendered_tag_detection_and_metric_pose(self):
        # Independently define physical corners, project, and render a tilted printed tag.
        K = np.array([[600., 0, 320], [0, 600., 240], [0, 0, 1]])
        D = np.zeros(5)
        obj = np.array([[-.04, .04, 0], [.04, .04, 0], [.04, -.04, 0], [-.04, -.04, 0]])
        rotation = np.array([2.8, .15, .2])
        translation = np.array([.02, -.01, .55])
        projected, _ = cv2.projectPoints(obj, rotation, translation, K, D)
        marker = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11), 7, 200)
        transform = cv2.getPerspectiveTransform(np.float32([[0, 0], [199, 0], [199, 199], [0, 199]]),
                                                projected.reshape(4, 2).astype(np.float32))
        rendered = cv2.warpPerspective(marker, transform, (640, 480), borderValue=255)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'tag.png'
            calibration = Path(directory) / 'calibration.json'
            cv2.imwrite(str(path), rendered)
            calibration.write_text(json.dumps({'image_size': [640, 480],
                                              'camera_matrix': K.tolist(), 'dist_coeffs': D.tolist()}))
            result = self.run_detector('--image', path, '--calibration', calibration, '--tag-size', .08)
            self.assertEqual(len(result['detections']), 1)
            detection = result['detections'][0]
            self.assertEqual(detection['id'], 7)
            np.testing.assert_allclose(detection['corners_px'], projected.reshape(4, 2), atol=1.5)
            np.testing.assert_allclose(detection['tvec_tag_to_camera_m'], translation, atol=.008)
            self.assertLess(detection['reprojection_rmse_px'], 1)
            estimated_R, _ = cv2.Rodrigues(np.array(detection['rvec_tag_to_camera']))
            expected_R, _ = cv2.Rodrigues(rotation)
            angle = np.arccos(np.clip((np.trace(estimated_R @ expected_R.T) - 1) / 2, -1, 1))
            self.assertLess(angle, .12)

    def test_wrong_resolution_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'image.png'
            calibration = Path(directory) / 'calibration.json'
            cv2.imwrite(str(path), np.full((240, 320), 255, np.uint8))
            calibration.write_text(json.dumps({'image_size': [640, 480], 'camera_matrix': np.eye(3).tolist(),
                                              'dist_coeffs': [0] * 5}))
            result = subprocess.run([sys.executable, str(ROOT / 'examples/apriltag_preview.py'),
                                     '--image', str(path), '--headless', '--calibration', str(calibration),
                                     '--tag-size', '.08'], capture_output=True, text=True, timeout=20)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('resolution does not match', result.stderr)

    def test_prebuilt_manifest_matches_every_image(self):
        manifest = json.loads((ROOT / 'prebuilt/manifest.json').read_text())
        self.assertEqual(len(manifest['sha256']), 4)
        for name, expected in manifest['sha256'].items():
            if name == 'CameraWebServer.ino.bin' and not (ROOT / 'prebuilt' / name).exists():
                continue  # Historical application image contains local Wi-Fi settings.
            self.assertEqual(hashlib.sha256((ROOT / 'prebuilt' / name).read_bytes()).hexdigest(), expected, name)


if __name__ == '__main__':
    unittest.main()
