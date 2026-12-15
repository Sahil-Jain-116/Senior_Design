"""Estimate camera intrinsics from diverse views of a flat chessboard."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, required=True, help='Directory of JPG/PNG chessboard views')
    parser.add_argument('--cols', type=int, default=9, help='Inner corners per row')
    parser.add_argument('--rows', type=int, default=6, help='Inner corners per column')
    parser.add_argument('--square-size', type=float, required=True, help='Chessboard square side in meters')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if min(args.cols, args.rows) < 3 or args.square_size <= 0:
        parser.error('Use at least 3 x 3 inner corners and a positive square size')
    grid = np.zeros((args.cols * args.rows, 3), np.float32)
    grid[:, :2] = np.mgrid[0:args.cols, 0:args.rows].T.reshape(-1, 2) * args.square_size
    object_points, image_points, names = [], [], []
    size = None
    for path in sorted(args.images.iterdir()):
        if path.suffix.lower() not in ('.jpg', '.jpeg', '.png'):
            continue
        gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if gray is None:
            continue
        current_size = [gray.shape[1], gray.shape[0]]
        if size is not None and current_size != size:
            raise ValueError('All calibration images must have the same resolution')
        size = current_size
        found, corners = cv2.findChessboardCornersSB(gray, (args.cols, args.rows))
        if found:
            object_points.append(grid.copy())
            image_points.append(corners)
            names.append(path.name)
        print(f'{path.name}: {"accepted" if found else "no board detected"}')
    if len(names) < 10:
        raise ValueError(f'Only {len(names)} usable views; collect at least 10, preferably 20 diverse views')
    rms, K, D, rvecs, tvecs = cv2.calibrateCamera(object_points, image_points, tuple(size), None, None)
    errors = []
    for obj, pixels, rvec, tvec in zip(object_points, image_points, rvecs, tvecs):
        projected, _ = cv2.projectPoints(obj, rvec, tvec, K, D)
        errors.append(float(np.sqrt(np.mean(np.sum((projected - pixels) ** 2, axis=2)))))
    result = {'image_size': size, 'camera_matrix': K.tolist(), 'dist_coeffs': D.flatten().tolist(),
              'calibration_rms_px': rms, 'square_size_m': args.square_size,
              'views': [{'file': name, 'rmse_px': error} for name, error in zip(names, errors)]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f'Saved {args.output}; calibration RMS: {rms:.3f} px. Validate on held-out views.')


if __name__ == '__main__':
    main()
