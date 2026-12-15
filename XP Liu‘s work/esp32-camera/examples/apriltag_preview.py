"""Read ESP32-CAM MJPEG, detect AprilTags, optionally estimate tag-to-camera pose."""
import argparse
import json
import threading
import time
from pathlib import Path

import cv2
import numpy as np


def square_points(size):
    """IPPE_SQUARE order matching OpenCV 4 ArUco canonical TL/TR/BR/BL corners."""
    h = size / 2.0
    return np.array([[-h, h, 0], [h, h, 0], [h, -h, 0], [-h, -h, 0]], np.float64)


class LatestFrame:
    """Continuously drain the stream; keep one decoded frame instead of a queue."""
    def __init__(self, url):
        self.cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG, [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 8000,
            cv2.CAP_PROP_READ_TIMEOUT_MSEC, 8000,
        ])
        if not self.cap.isOpened():
            self.cap.release()
            raise RuntimeError(f'Cannot open {url}. Close other stream clients first.')
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.frame = None
        self.sequence = 0
        self.failed = False
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self):
        try:
            while not self.stop.is_set():
                ok, frame = self.cap.read()
                if not ok:
                    with self.lock:
                        self.failed = True
                    break
                with self.lock:
                    self.frame = frame
                    self.sequence += 1
        finally:
            self.cap.release()

    def get(self):
        with self.lock:
            return self.sequence, self.frame, self.failed

    def close(self):
        self.stop.set()
        self.thread.join(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--ip', help='Camera IPv4 address')
    source.add_argument('--image', type=Path, help='Detect tags in a saved image')
    parser.add_argument('--family', choices=['16h5', '25h9', '36h10', '36h11'], default='36h11')
    parser.add_argument('--calibration', type=Path, help='JSON from calibrate.py')
    parser.add_argument('--tag-size', type=float, help='Detected tag boundary side length in meters')
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--frames', type=int, default=0, help='Stop after N processed frames (0: unlimited)')
    parser.add_argument('--output', type=Path, help='JSON Lines file of detection results')
    args = parser.parse_args()
    if bool(args.calibration) != (args.tag_size is not None):
        parser.error('--calibration and --tag-size must be supplied together')
    if args.tag_size is not None and args.tag_size <= 0:
        parser.error('--tag-size must be positive')
    if args.frames < 0:
        parser.error('--frames cannot be negative')
    if cv2.__version__.split('.')[0] != '4':
        parser.error('This example requires OpenCV 4; install requirements.txt')
    dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, 'DICT_APRILTAG_' + args.family))
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    detector = cv2.aruco.ArucoDetector(dictionary, params)
    calibration = json.loads(args.calibration.read_text()) if args.calibration else None
    if calibration:
        K = np.asarray(calibration['camera_matrix'], dtype=np.float64)
        D = np.asarray(calibration['dist_coeffs'], dtype=np.float64)
        if K.shape != (3, 3) or not np.isfinite(K).all() or not np.isfinite(D).all():
            raise ValueError('Invalid camera calibration')
    stream = None
    output = None
    try:
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            output = args.output.open('w', encoding='utf-8')
        if args.ip:
            stream = LatestFrame(f'http://{args.ip}:81/stream')
        else:
            still = cv2.imread(str(args.image))
            if still is None:
                raise ValueError(f'Cannot read image: {args.image}')
        count = 0
        previous = 0
        start = time.monotonic()
        while True:
            if stream:
                sequence, frame, failed = stream.get()
                if failed:
                    raise RuntimeError('Camera stream disconnected; check power and Wi-Fi, then restart')
                if frame is None or sequence == previous:
                    time.sleep(0.005)
                    continue
                previous = sequence
            else:
                sequence, frame = 1, still
            height, width = frame.shape[:2]
            if calibration and calibration['image_size'] != [width, height]:
                raise ValueError('Image resolution does not match calibration; do not reuse mismatched intrinsics')
            corners, ids, _ = detector.detectMarkers(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
            detections = []
            shown = frame.copy() if not args.headless else None
            if ids is not None:
                if shown is not None:
                    cv2.aruco.drawDetectedMarkers(shown, corners, ids)
                for marker, tag_id in zip(corners, ids.flatten()):
                    points = marker.reshape(4, 2).astype(np.float64)
                    detection = {'id': int(tag_id), 'corners_px': points.tolist()}
                    if calibration:
                        ok, rvec, tvec = cv2.solvePnP(square_points(args.tag_size), points, K, D,
                                                    flags=cv2.SOLVEPNP_IPPE_SQUARE)
                        if ok and tvec[2, 0] > 0:
                            projected, _ = cv2.projectPoints(square_points(args.tag_size), rvec, tvec, K, D)
                            error = np.sqrt(np.mean(np.sum((projected.reshape(4, 2) - points) ** 2, axis=1)))
                            detection.update(rvec_tag_to_camera=rvec.flatten().tolist(),
                                             tvec_tag_to_camera_m=tvec.flatten().tolist(),
                                             reprojection_rmse_px=float(error))
                            if shown is not None:
                                cv2.drawFrameAxes(shown, K, D, rvec, tvec, args.tag_size / 2)
                    detections.append(detection)
            count += 1
            result = {'received_sequence': sequence, 'host_time_unix_s': time.time(),
                      'image_size': [width, height], 'detections': detections}
            line = json.dumps(result)
            if output:
                output.write(line + '\n')
                output.flush()
            if args.headless or not stream:
                print(line, flush=True)
            if shown is not None:
                fps = count / max(time.monotonic() - start, 1e-6)
                cv2.putText(shown, f'Processed {fps:.1f} FPS | q: quit', (10, 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.imshow('ESP32-CAM AprilTags', shown)
                if cv2.waitKey(1 if stream else 0) & 0xff in (ord('q'), 27):
                    break
            if not stream or (args.frames and count >= args.frames):
                break
    finally:
        if stream:
            stream.close()
        if output:
            output.close()
        if not args.headless:
            cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
