# Package checks — 2026-11-10

The published camera sketch files and Urbana bridge artifacts were compared byte-for-byte with the local files used for the successful hardware tests. All four supplied ESP32 binary hashes match `prebuilt/manifest.json`. Packaging did not rebuild or reflash the cameras.

All six Python command-line entry points successfully displayed their help using an isolated Python 3.12 environment with `requirements.txt` installed. Four offline regression tests passed:

1. A blank image produces no detections.
2. A synthetically rendered, tilted tag36h11 tag is detected with the expected ID/corner ordering and recovers its known relative pose within the test tolerances.
3. A calibration/image resolution mismatch is rejected.
4. All prebuilt firmware images match their manifest hashes.

These tests verify software behavior, not physical localization accuracy. See `tests/test_camera_package.py` for the exact synthetic geometry and tolerances.

A packaging-time HTTP request to camera 2's previous DHCP address, `192.168.137.183`, timed out. No new online success is claimed by this packaging check. The earlier successful physical camera tests remain documented in the dated folders; neither simultaneous multi-camera throughput nor real AprilTag positioning accuracy has been measured.
