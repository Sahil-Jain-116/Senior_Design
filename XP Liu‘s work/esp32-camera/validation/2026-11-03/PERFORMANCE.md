# ESP32-CAM measured performance

Measured: 2026-11-03T19:32:12.130371-06:00

Firmware: Arduino ESP32 2.0.17 CameraWebServer, AI Thinker pin map, CPU 160 MHz, XCLK 20 MHz, JPEG quality 10. Computer connected to the camera Wi-Fi AP. Browser preview paused during the test.

Each resolution: 2 seconds stream warmup followed by at least 15 seconds of measurement. Original QVGA setting: additional 45-second run. Every received JPEG was fully decoded and its dimensions checked.

| Resolution | Received FPS | Mean JPEG KiB | JPEG payload Mbps | P95 frame gap ms | Max gap ms | Invalid JPEGs |
|---|---:|---:|---:|---:|---:|---:|
| 96x96 | 49.09 | 1.65 | 0.664 | 45.1 | 218.9 | 0 |
| 160x120 | 47.77 | 2.61 | 1.020 | 45.9 | 285.7 | 0 |
| 176x144 | 47.37 | 2.88 | 1.116 | 49.7 | 87.1 | 0 |
| 240x176 | 43.37 | 3.88 | 1.380 | 50.7 | 224.0 | 0 |
| 240x240 | 31.39 | 4.80 | 1.235 | 63.5 | 897.0 | 0 |
| 320x240 | 27.78 | 5.97 | 1.359 | 87.9 | 221.8 | 0 |
| 400x296 | 25.12 | 8.42 | 1.733 | 86.9 | 207.5 | 0 |
| 480x320 | 20.51 | 8.48 | 1.424 | 91.5 | 233.2 | 0 |
| 640x480 | 17.01 | 14.27 | 1.988 | 94.8 | 299.9 | 0 |
| 800x600 | 12.25 | 21.47 | 2.154 | 144.7 | 277.9 | 0 |
| 1024x768 | 7.92 | 30.19 | 1.959 | 204.3 | 352.1 | 0 |
| 1280x720 | 6.71 | 32.98 | 1.814 | 257.8 | 370.4 | 0 |
| 1280x1024 | 5.37 | 46.13 | 2.028 | 306.2 | 508.6 | 0 |
| 1600x1200 | 4.00 | 66.14 | 2.169 | 437.1 | 697.8 | 0 |
| 320x240-stability | 32.13 | 5.98 | 1.573 | 67.1 | 1126.2 | 0 |

FPS = (received frame count - 1) / time between the first and last complete received frame. JPEG payload bitrate excludes HTTP/TCP/Wi-Fi overhead. Frame gap is arrival spacing, not glass-to-glass latency. Camera timestamps are recorded separately in results.json and per-frame CSVs.

No sensor frame counter is provided, so these measurements cannot prove zero sensor-side drops. Results depend on the current scene, lighting/automatic exposure, Wi-Fi conditions, firmware and CPU clock. These short runs are not a long-duration reliability qualification.

Original settings and restored settings are in results.json. Samples are saved as one JPEG per setting. No audio was measured.
