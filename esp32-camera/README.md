# ESP32-CAM cameras for ECE445 Group 55

Firmware, Urbana USB-to-UART bridge, flashing tools, camera checks, and host-side AprilTag examples for the team's AI Thinker ESP32-CAM boards. The ESP32 sends JPEG images over Wi-Fi; the computer performs AprilTag detection and pose estimation.

## Test Wi-Fi

| Setting | Value |
| --- | --- |
| SSID | `Group55` |
| Password | `YOUR_WIFI_PASSWORD` |
| Band | **2.4 GHz** |
| Tested security | WPA2-Personal |
| Address assignment | DHCP |

These are intentionally shared test credentials. The supplied prebuilt firmware already contains them. Use the same credentials on the school router or a Windows mobile hotspot. This is station firmware: the camera joins an existing network and does not create its own access point.

Connect the computer, phones, and cameras to the same LAN. A computer connected to a router's **LAN** port can reach its Wi-Fi clients if client isolation is disabled. The router's WAN port connects upstream; it is not a client LAN port. For a Windows hotspot, share the computer's working Internet connection and select the 2.4 GHz band. Internet access is not required for local camera streaming.

## Quick start: already flashed cameras

1. Power the camera through its **5V** and **GND** pins. Leave **IO0 disconnected from GND** during normal operation. The UART bridge is only needed for flashing or startup diagnostics.
2. Enable the test network above. Find the camera IP in the router/hotspot client list by its MAC address, or read the startup serial log.
3. Open `http://CAMERA_IP/` for the web interface. Stop the browser stream before running another stream client.
4. Install Python dependencies and run the check below. Commands in this README assume the current directory is `esp32-camera/`.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$cameraIp = "192.168.137.183" # Example only: replace with the current DHCP address
.\.venv\Scripts\python.exe tools/verify_camera.py --ip $cameraIp
```

The verifier saves `output/verification/capture.jpg` and `verification.json`, checks `/status`, and fully decodes 30 MJPEG frames. Python 3.12 on Windows was used for the packaged examples. On Linux, use `python3` to create the environment and `.venv/bin/python` afterward.

### HTTP interfaces

| Purpose | URL |
| --- | --- |
| Browser controls | `http://CAMERA_IP/` |
| One JPEG image | `http://CAMERA_IP/capture` |
| MJPEG stream | `http://CAMERA_IP:81/stream` |
| Current settings as JSON | `http://CAMERA_IP/status` |
| Set VGA 640 x 480 | `http://CAMERA_IP/control?var=framesize&val=8` |
| Set JPEG quality 10 | `http://CAMERA_IP/control?var=quality&val=10` |

The control endpoints use GET. Settings are reset to firmware defaults on reboot. Lower JPEG quality numbers mean higher image quality. The stream is multipart JPEG, not RTSP or H.264. Use one stream consumer per camera; another active browser stream can prevent your program from receiving frames.

Save an image or select VGA from PowerShell:

```powershell
New-Item -ItemType Directory -Force output | Out-Null
Invoke-WebRequest -Uri "http://$cameraIp/control?var=framesize&val=8" | Out-Null
Invoke-WebRequest -Uri "http://$cameraIp/capture" -OutFile output/snapshot.jpg
```

## AprilTag detection and localization

Start at **640 x 480**, JPEG quality **10**, with good lighting and one host reader. The historical single-camera transport test delivered about **17 FPS** at VGA; this is not a promised detection rate or a measurement of localization accuracy. Use QVGA when tags remain large enough in the image and throughput matters more; use SVGA when small/distant tags need more pixels. Measure with the actual scene and number of active cameras.

```powershell
# Use a printed AprilTag from the tag36h11 family.
.\.venv\Scripts\python.exe examples/apriltag_preview.py --ip $cameraIp

# Detect in a saved image without opening a window.
.\.venv\Scripts\python.exe examples/apriltag_preview.py --image output/snapshot.jpg --headless

# Write detected IDs and pixel corners as JSON Lines.
.\.venv\Scripts\python.exe examples/apriltag_preview.py --ip $cameraIp --headless --frames 100 --output output/tags.jsonl
```

Press `q` or Escape to stop the live preview. The reader continuously drains the stream and retains the newest decoded frame. It intentionally skips frames when processing is slower than reception. Displayed FPS is host processing rate; host timestamps are not synchronized camera exposure timestamps.

Detection alone gives tag IDs and image corners. Metric translation and rotation require an **individual calibration for each camera at the selected resolution** and the actual printed tag size:

```powershell
.\.venv\Scripts\python.exe examples/calibrate.py --images output/calibration-views --cols 9 --rows 6 --square-size 0.025 --output output/camera2-vga.json
.\.venv\Scripts\python.exe examples/apriltag_preview.py --ip $cameraIp --calibration output/camera2-vga.json --tag-size 0.080 --output output/poses.jsonl
```

The dimensions above are examples, not measured team hardware values. Read [AprilTag calibration and coordinate frames](docs/APRILTAG.md) before interpreting the pose. No calibration file or claimed physical positioning accuracy is included.

## Camera inventory and defaults

| Camera | Wi-Fi MAC | Last verified IP | Network / date |
| --- | --- | --- | --- |
| Original camera | `d8:bf:c0:99:6e:fc` | `192.168.31.181` | Group55 router, 2026-11-03 |
| Additional camera 1 | `d8:bf:c0:8a:26:b0` | `192.168.137.32` | Group55 Windows hotspot, 2026-11-10 |
| Additional camera 2 | `d8:bf:c0:8b:8c:1c` | `192.168.137.183` | Group55 Windows hotspot, 2026-11-10 |

Addresses are historical DHCP leases, not permanent assignments. All three currently use the same firmware hostname (`esp32-cam-group55`), so identify cameras by MAC/IP. Reserve separate DHCP addresses on the router if stable addresses are needed.

Defaults: AI Thinker pin map, 4 MB flash, PSRAM enabled when found, QVGA 320 x 240, JPEG quality 10, CPU 160 MHz, camera XCLK 20 MHz, flash DIO 40 MHz, serial 115200 baud. Startup captures a diagnostic JPEG over UART before connecting to Wi-Fi. PSRAM provides two frame buffers and latest-frame grabbing. The firmware retries Wi-Fi connection and enables automatic reconnect.

## Flashing or rebuilding

Build the application from [the camera source](firmware/CameraWebServer) with your own local network configuration. Follow the [wiring, build and flashing instructions](docs/FLASHING.md#build-the-camera-source). The original tested application image is held privately because it contains its network settings.

## Measurements and verification

Historical 2026-11-03 measurements used the original camera's earlier AP network, one MJPEG client, quality 10, CPU 160 MHz, and a 2-second warm-up before each 15-second sample. They characterize that test, not the later Windows hotspot or simultaneous cameras.

| Resolution | Delivered FPS |
| --- | ---: |
| 320 x 240 | 27.78 |
| 400 x 296 | 25.12 |
| 640 x 480 | 17.01 |
| 800 x 600 | 12.25 |
| 1024 x 768 | 7.92 |
| 1280 x 720 | 6.71 |
| 1600 x 1200 | 4.00 |

See [the full historical report](validation/2026-11-03/PERFORMANCE.md) and adjacent per-frame CSV files for all 14 resolutions. The separate 45-second QVGA sample delivered 32.13 FPS, with one gap over 500 ms (maximum 1126 ms). All received JPEGs decoded; this does not establish zero sensor-frame loss or low end-to-end latency.

On 2026-11-10, each additional camera was separately flashed with verification, joined the hotspot, returned a valid QVGA snapshot, and delivered 30 decodable MJPEG frames. See [records](validation/2026-11-10/results.json), [camera 1 snapshot](validation/2026-11-10/camera1.jpg), and [camera 2 snapshot](validation/2026-11-10/camera2.jpg). The cameras were tested sequentially, not simultaneously. These images are connectivity checks, not AprilTag tests.

To repeat the full throughput benchmark (about five minutes):

```powershell
.\.venv\Scripts\python.exe tools/benchmark.py --ip $cameraIp --output output/performance
```

It changes resolution and quality during the test, then attempts to restore the original settings. If power or connectivity is lost during cleanup, restore settings manually or reboot. To run synthetic detection/pose and packaging checks without a camera:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Files

| Directory | Contents |
| --- | --- |
| `firmware/CameraWebServer/` | Modified camera source and Wi-Fi template |
| `prebuilt/` | Boot images and historical checksums |
| `urbana/` | UART bridge Verilog, constraints, bitstream, Vivado scripts |
| `tools/` | Backup/flash, boot-log capture, HTTP verification, throughput benchmark |
| `examples/` | AprilTag preview/pose and chessboard calibration |
| `validation/` | Dated measurements, board records, and sample images |
| `docs/` | Flashing and localization instructions |
| `licenses/` | Upstream license texts; see [third-party notes](THIRD_PARTY.md) |

Original full-flash backups remain local. New backups, calibration output, environments, and build products are ignored by Git. The repository includes the intentionally shared test-network credentials above.
