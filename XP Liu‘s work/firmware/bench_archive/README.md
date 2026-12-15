# Historical bench firmware and measurements

The [installed Wi-Fi drive firmware](../mainboard_wifi_drive/README.md) is the starting point for operating the car. These development builds preserve the individual bench experiments. Each Arduino sketch folder keeps its matching entry point.

| Sketch or fixture | Purpose |
| --- | --- |
| [Read-only dual-UWB diagnostic](../mainboard_uwb_test/) | Query either UART and print responses and port counters. |
| [mainboard_uwb_test](mainboard_uwb_test/) | Earlier UWB build with commands that can change, save and restart the J14 module configuration. |
| [mainboard_sensor_test](mainboard_sensor_test/) | Left ToF identification and ranging with UWB queries. |
| [mainboard_sensor_jog](mainboard_sensor_jog/) | Short right-wheel pulse with supply and driver checks. |
| [mainboard_encoder](mainboard_encoder/) | Right-wheel quadrature transitions and direction. |
| [mainboard_speed_test](mainboard_speed_test/) | Right-wheel speed trials, hardware counter and sampled encoder data. |
| [dual_bench](dual_bench/) | Paired ToF acquisition, dual UWB reporting and individual raised-wheel forward/reverse pulses. |
| [j14_ram_probe](j14_ram_probe/) | Low-level ESP32-S3 UART diagnostics and RAM linker script for the J14 investigation. |

[Measurements](measurements/) contains three right-wheel CSV trials, UART logs from both ends of a UWB test, the December 1 dual-sensor/wheel log and the December 1 camera snapshot and verification JSON. The configuration and wiring in each log describe that run.
