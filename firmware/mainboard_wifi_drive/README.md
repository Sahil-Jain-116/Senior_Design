# Robot v0.4 field test guide

Use this guide for the assembled two-wheel robot with the ESP32-S3 Wi-Fi drive firmware and the separate AI Thinker ESP32-CAM. The Wi-Fi drive firmware was installed on December 1, 2026. The previously programmed camera was tested with it that day. **Start with the installed firmware. You can drive the car, view the camera and read the sensors before installing a compiler.** Use the flashing sections for recovery, a replacement board or a firmware change.

Open [mainboard_wifi_drive.ino](mainboard_wifi_drive.ino) in Arduino IDE to read the startup, Wi-Fi controls and main loop. Keep the whole sketch folder together, including `peripherals.cpp` and `controls.h`. Section 4 explains how to create the local Wi-Fi header before compiling.

## 1. Connect to the robot

1. Support the chassis so both wheels rotate freely. Power the assembled robot from its normal supply. The mainboard USB-C cable carries programming and serial data. The mainboard also needs its normal power supply when connected to USB.
2. On the test PC, open **Settings → Network & internet → Mobile hotspot**. Choose Wi-Fi sharing, set the network name to **Group55**, choose your local password and update the [camera network settings](../../esp32-camera/README.md#test-wi-fi), select **2.4 GHz** and turn the hotspot on. Use WPA2 if the host offers a security choice. If another computer is already hosting Group55, join that network as a client. Use one access point for this test so the car, camera and operator share the same LAN.
3. Power the camera with the car. In the hotspot's connected-device list, match the MAC addresses below and copy the **current** IPv4 addresses. DHCP can give either board a different address after a restart or on a new computer.
4. Open the car and camera home pages in separate browser tabs. On the PC hosting the hotspot, the pages are reachable directly through its hotspot adapter.

| Device on this robot | MAC | Last observed address, December 1 | First check |
| --- | --- | --- | --- |
| Car mainboard, ESP32-S3 | `70:04:1D:AF:76:A0` | `192.168.137.223` | Open `http://CAR_IP/status`. At rest expect `motion="stopped"`, `run=0` and `pwm=[0,0]`. |
| Camera, ESP32-CAM | `D8:BF:C0:8B:8C:1C` | `192.168.137.203` | Open `http://CAMERA_IP/capture`. Move a hand into view and refresh to confirm a fresh image. |

Commands below use Windows PowerShell. From the repository root, set these variables to the addresses you found. Example values are from the table.

```powershell
$carIp = '192.168.137.223'
$cameraIp = '192.168.137.203'
Invoke-RestMethod "http://$carIp/status"
Start-Process "http://$carIp/"
Start-Process "http://$cameraIp/"
```

## 2. Read every sensor and status signal

Keep the drive page open for wheel tests. Connect the mainboard's USB-C data cable for ToF and UWB. A camera stream, the car's Wi-Fi status and the car's USB log can run at the same time.

| Device | Where to read it | What to look for |
| --- | --- | --- |
| Left / right wheel encoders, J12 / J13 | Car `GET /status` → `encoders[0]` / `encoders[1]` | Signed quadrature counts. Compare two readings over a short interval. The hardware counters reset at their configured ±30,000 limits and on reboot. |
| Left / right VL53L4CD ToF, J17 / J18 | Mainboard USB, lines starting `TOF side=0` / `TOF side=1` | `mm` is millimetres, `status` is the optical range status, `err` is the driver transaction result. For a target test use positive distances, `status=0`, `err=0`. |
| Left / right MaUWB, J14 / J15 | Mainboard USB, lines starting `J14 RX` / `J15 RX` | Look for `AT+RANGE`, advancing sequence numbers, a valid mask and an anchor ID. The vendor reports distances in **centimetres**. |
| Battery estimate | Car `GET /status` → `battery_mv` | Divide by 1000 for volts. The ADC uses a nominal 5× divider correction. Check TP1 against TP6/GND with a meter for a voltage reference. |
| Motor driver faults and commanded output | Car `GET /status` → `driver_ok`, `motion`, `run`, `pwm`, `last_stop` | `driver_ok=true` means both active-low fault inputs are high at the sample. `pwm` contains the commanded left/right duty counts out of 255. Use encoders and visual observation to verify motion. |
| Camera | Camera `GET /status`, `/capture`, port 81 `/stream` | Camera settings, one JPEG, or a continuous MJPEG stream. AprilTag detection runs on the computer. |

### Record the car's Wi-Fi readings

This captures 20 timestamped samples while you turn a wheel by hand or a teammate operates the drive page. It sends only status requests. Run it in a PowerShell window with `$carIp` set.

```powershell
1..20 | ForEach-Object {
    $s = Invoke-RestMethod "http://$carIp/status" -TimeoutSec 3
    [pscustomobject]@{
        time = (Get-Date).ToString('o')
        motion = $s.motion
        left = $s.encoders[0]
        right = $s.encoders[1]
        battery_mv = $s.battery_mv
        driver_ok = $s.driver_ok
        run = $s.run
        pwm_left = $s.pwm[0]
        pwm_right = $s.pwm[1]
        last_stop = $s.last_stop
    }
    Start-Sleep -Milliseconds 250
} | Export-Csv -NoTypeInformation "car-status-$(Get-Date -Format yyyyMMdd-HHmmss).csv"
```

### Record both ToFs and both UWB modules over one USB cable

Find the mainboard's port in Windows Device Manager or with the first command below. The tested ESP32-S3 appeared as `USB\VID_303A&PID_1001` on COM8. Use the port assigned by your PC. Close any Arduino Serial Monitor or other app using it. In a second PowerShell window, run this **15-second, read-only capture**. It prints the sensor lines live and saves them together with host timestamps.

```powershell
Get-CimInstance Win32_SerialPort | Select-Object DeviceID, Name, PNPDeviceID
$carPort = 'COM8'
$log = "car-usb-$(Get-Date -Format yyyyMMdd-HHmmss).txt"
$port = [System.IO.Ports.SerialPort]::new($carPort, 115200)
$port.DtrEnable = $true
$port.ReadTimeout = 300
try {
    $port.Open()
    $timer = [Diagnostics.Stopwatch]::StartNew()
    while ($timer.Elapsed.TotalSeconds -lt 15) {
        try {
            $line = $port.ReadLine().Trim()
            if ($line) { "$(Get-Date -Format o) $line" | Tee-Object -FilePath $log -Append }
        } catch [System.TimeoutException] { continue }
    }
} finally { $port.Dispose() }

Select-String -Path $log -Pattern 'TOF side=0','TOF side=1'
Select-String -Path $log -Pattern 'J14 RX','J15 RX'
```

For a quick visual check, Arduino Serial Monitor at **115200 baud** shows the same data. Opening a serial monitor can reset the board, so park before opening it. The drive firmware also prints a `WIFI state=... ip=... mac=...` heartbeat. This firmware listens to the UWB modules and forwards their output. It has no USB console for sending AT configuration commands. Its HTTP `/status` contains the wheel, power and drive fields listed above. Use USB for the two ToFs and both UWB streams.

### Check each physical device

- **Encoders and wheel direction.** With the car stopped and raised, turn just the left wheel by hand. The first count should change. Repeat on the right and check the second count. Next hold **Forward** briefly on the car page, then release. For physical forward, the **bottom of both tires should move toward the rear**. Repeat with Reverse and confirm both directions change. During the December 1 wireless forward test the encoder deltas were **+283 left and −347 right**. Use the visual check before lowering this chassis. Mirrored wheel mounting and encoder polarity affect the sign. Power down before changing motor leads.
- **Stop response.** The page renews the drive command while a direction is held. Release the button or press **Stop**, then read `/status` and confirm `run=0` and `pwm=[0,0]`. When renewals cease, the motor task expires the command after approximately **450 ms**. The current firmware caps duty at 76/255. A low battery estimate, driver fault or Wi-Fi disconnect can also stop motion.
- **ToF.** Face a flat matte target toward one sensor about **200 mm** away. Move it to about **400 mm** while keeping the other sensor pointed at a fixed target. Record several valid samples at each position, then swap sides. Confirm that the expected side follows the movement. For example, `TOF side=0 mm=148 status=0 err=0` is a usable left reading. A long-distance value with `status=4`, or a repeated `0 mm` against a target at 200 mm, needs investigation. Check the lens opening, aim, harness and XSHUT line. If one side produces no lines, restart with the sensor already connected. The firmware initializes each side at boot.
- **UWB.** Both car modules were restored to tag ID 0, PAN `1111`, after the bench test. For a simple range test, use a compatible, powered anchor on that PAN with matching radio settings and a clear signal path. Test tags individually if they share an ID. For simultaneous independent tracking, provision distinct tag IDs compatible with the anchor configuration. The two on-car tags alone do not provide a tag-to-anchor measurement. A line such as `J14 RX AT+RANGE=tid:0,mask:01,seq:205,range:(90,0,0,0,0,0,0,0),ancid:(0,-1,-1,-1,-1,-1,-1,-1)` reports **90 cm to anchor 0** in the first valid slot. Use the mask and matching anchor ID to select valid slots. Move a tag a known distance and log the change. If no range frames appear, check the anchor, roles, IDs, PAN and power before diagnosing a UART fault. During the bench test the right module was temporarily made an anchor, and both ports returned matching frame sequences. Absolute accuracy was not measured. [Module commands and frame format](../../Robot_V1/procurement/sources/MaUWB_manual.pdf)
- **Battery and driver.** Read the battery estimate at rest and during a brief wheel command. If `last_stop` reports `low battery` (threshold 6300 mV) or `driver fault`, release the command and check the supply and driver before retrying. The field is the most recent stop reason. The drive firmware exposes one combined fault flag. [Mainboard power test points](https://github.com/UILPX/ECE445/blob/f8547e6f5251b7d4483eff8ba2082be2c6ec8044/firmware/TEAM_TEST_GUIDE.md)

**UWB check with the two modules on the chassis.** If an external anchor is unavailable, the December 1 bench pairing used J14 as tag 0 and J15 as anchor 0 on PAN `1111`. Changing roles requires direct access to the module's 115200-baud, 3.3 V UART or a separate configuration fixture. Keep one transmitter connected to each module RX. To reproduce the test, first read and record the right module's settings with `AT+GETCFG?` and `AT+GETPAN?`. For the recorded starting configuration `0,0,1,1`, send `AT+SETCFG=0,1,1,1`, wait for `OK`, send `AT+SAVE`, wait for `OK`, then send `AT+RESTART`. Reconnect the module to J15 with power off. After power-up, collect matching sequence numbers on J14 and J15. Return the right module to its recorded configuration using the same set/save/restart sequence and verify it with `AT+GETCFG?`. The short separation on the chassis makes this a communication check; use measured, separated positions to evaluate accuracy.

## 3. Use the installed camera firmware

The ESP32-CAM joins Group55 independently of the car. For Wi-Fi use, power off and fit **JP1**. Connect **J22 pin 1 → camera 5V** and **J22 pin 2 → camera GND**. The square pad marks pin 1. Leave camera IO0 released during normal boot. Keep the lens ribbon on the camera module. The camera and drive page use different IPs. [Camera connector and optional UART wiring](https://github.com/UILPX/ECE445/blob/f8547e6f5251b7d4483eff8ba2082be2c6ec8044/Robot_V1/v0.4/Engineering.txt)

| Task | Browser URL |
| --- | --- |
| View camera controls | `http://CAMERA_IP/` |
| Read back image settings | `http://CAMERA_IP/status` |
| Capture one image | `http://CAMERA_IP/capture` |
| Watch live video | `http://CAMERA_IP:81/stream` |

To save a photo, run `Invoke-WebRequest "http://$cameraIp/capture" -OutFile snapshot.jpg`. To test the stream or detect tags, close other camera streaming tabs first. From the repository root, use the supplied Python tools. The examples use Python 3.12 and the camera IP variable set in section 1.

```powershell
Push-Location esp32-camera
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools/verify_camera.py --ip $cameraIp
.\.venv\Scripts\python.exe examples/apriltag_preview.py --ip $cameraIp
Pop-Location
```

The verifier writes `esp32-camera/output/verification/capture.jpg` and `verification.json`. Look for `valid_stream_frames=30` in the result. The preview shows detected tag IDs and corners on the computer. Press **Q** or **Esc** to close it. Metric pose also needs a camera calibration at the test resolution and the measured tag edge length. The installed mainboard firmware does not receive camera frames or tag poses. The optional camera UART emits a startup JPEG and Wi-Fi diagnostics. [Camera package](../../esp32-camera/README.md) · [AprilTag calibration and pose](../../esp32-camera/docs/APRILTAG.md)

## 4. Flash the ESP32-S3 mainboard from source

Use the mainboard's USB-C port. For the separate ESP32-CAM, follow section 5. Allow the person operating the car to finish first. Raise the chassis, stop the drive, supply normal mainboard power and close programs using the COM port. The following builds the Wi-Fi drive sketch for the **16 MB ESP32-S3 with no PSRAM**.

1. Install Git and Arduino CLI. Clone the main branch into a short path and open PowerShell in the repository root. You can also [download the main branch ZIP](https://github.com/UILPX/ECE445/archive/refs/heads/main.zip), extract it, and open PowerShell in the extracted folder containing both `firmware` and `esp32-camera`. ZIP users can skip the clone command.

   ```powershell
   git clone --branch main https://github.com/UILPX/ECE445.git C:\src\ECE445
   Set-Location C:\src\ECE445
   ```

2. Install the exact board core and ToF library. Copy the included team network settings into the sketch's local header. This example uses the same credentials as the already-flashed camera.

   ```powershell
   $index = 'https://espressif.github.io/arduino-esp32/package_esp32_index.json'
   arduino-cli core update-index --additional-urls $index
   arduino-cli core install esp32:esp32@2.0.17 --additional-urls $index
   arduino-cli lib update-index
   arduino-cli lib install 'STM32duino VL53L4CD@1.0.5'
   $sketch = 'firmware/mainboard_wifi_drive'
   Copy-Item esp32-camera/firmware/CameraWebServer/wifi_credentials.example.h "$sketch/wifi_credentials.h"
   ```

3. Build, find the mainboard port, and upload. The board setting enables native hardware USB CDC/JTAG. Preserve the full board string.

   ```powershell
   $board = 'esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=disabled,FlashMode=dio'
   $build = Join-Path $env:TEMP 'ece445-drive-build'
   arduino-cli compile --fqbn $board --build-path $build $sketch
   arduino-cli board list
   $carPort = 'COM8'  # Replace with the mainboard port on this PC.
   arduino-cli upload --fqbn $board --port $carPort --build-path $build $sketch
   ```

   Continue to upload only after compilation succeeds. If the port fails to synchronize, check main power, the USB data cable and the selected COM port. If needed, hold the mainboard **BOOT** button, tap and release **RESET/EN**, then release **BOOT** and retry. After a successful upload, reset with BOOT released. A Windows path-length error during compilation can be addressed with a short checkout, build directory and Arduino data path. [Mainboard USB and build notes](https://github.com/UILPX/ECE445/blob/f8547e6f5251b7d4483eff8ba2082be2c6ec8044/firmware/mainboard_bringup/README.md)

4. Confirm the flash tool reports verification, then check Group55 for the mainboard MAC. Open its `/status`, confirm the stopped state, reconnect USB logging and repeat one raised-wheel direction test. Uploading a new build replaces the installed drive application. This checkout contains the corresponding [main Arduino sketch](mainboard_wifi_drive.ino) and [peripheral source](peripherals.cpp).

## 5. Restore the separate ESP32-CAM only if needed

The camera installed on the robot already joined Group55 and returned **30 decoded 320 × 240 frames** on December 1. For a replacement camera or firmware recovery, use the repository's **AI Thinker ESP32, 4 MB** camera images. The camera package provides its own backup, target identification and flash verification.

1. Power down and disconnect the camera from the car harness. On the tested Urbana setup, use one regulated 5 V supply, a common ground and 3.3 V UART logic. Wire Urbana PMODA pin 1 to camera `U0R`, pin 2 to `U0T`, and pin 5 to ground. Use Urbana's **PROG/UART/PWR** USB port. The wiring guide identifies the PMODA subsection and the camera supply connections.
2. From the repository root, load the Urbana bridge and list its ports. Use Vivado on PATH and the Python environment from section 3. Keep Urbana powered after loading the bridge.

   ```powershell
   Push-Location esp32-camera  # From the repository root
   vivado -mode batch -source urbana/program_bridge.tcl
   .\.venv\Scripts\python.exe -m serial.tools.list_ports -v
   ```

3. With the camera powered off, connect **IO0 to GND**, then apply camera power to enter download mode. Select the **Urbana FTDI UART** port from the list. From the same PowerShell window, run the flasher with a new backup directory. COM3 is an example.

   ```powershell
   $bridgePort = 'COM3'
   .\.venv\Scripts\python.exe tools/flash.py --port $bridgePort --output "backups/camera-$(Get-Date -Format yyyyMMdd-HHmmss)"
   Pop-Location
   ```

4. After verification, power the camera down, remove the IO0-to-GND jumper, disconnect the programming harness and restore the car's camera power wiring. Start Group55, power up, identify the camera's current IP and repeat the 30-frame check in section 3. [Illustrated wiring references, bridge setup and camera recovery](../../esp32-camera/docs/FLASHING.md)

## 6. Report the run

Send the test operator's date, car/camera MAC and IP, the USB log, the status CSV, one JPEG and the camera verification JSON. For each ToF record the two ruler distances and corresponding valid measurements. For UWB record the reporting port, tag ID, anchor ID, measured separation and reported range. For the wheels record **which direction the bottom of each tire moved** and the before/after encoder counts.

The remaining physical checks from December 1 are both ToFs against known targets, UWB distance accuracy against a measured baseline, and forward wheel direction on the assembled chassis. Earlier, the left ToF produced valid readings near 148 mm. A later dual-sensor run identified both devices but yielded status 4 on the left and repeated 0 mm on the right. Treat these as observations to reproduce when testing the optics and mounting.
