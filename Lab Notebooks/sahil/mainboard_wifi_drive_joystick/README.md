# Group55 leader mainboard for Arduino-ESP32 3.x

Use this sketch on the **v0.4 ESP32-S3 mainboard**. It joins a 2.4 GHz Wi-Fi network and hosts a drive page. Drag the on-screen joystick to drive, or focus it and hold the arrow keys. The joystick springs back to center on release. Push up or down for forward or reverse, sideways for a pivot, and diagonally for a moving turn. Distance from center sets speed up to the board's existing 76/255 PWM limit.

The page displays the two ToF ranges, the latest printable message from each UWB module, encoder counts, battery voltage, motor PWM and driver health. The ToF readings are operator feedback. The joystick controls movement manually.

## Upload in Arduino IDE on Windows

1. Extract the **entire ZIP**. Open the folder named `mainboard_wifi_drive` and double-click **mainboard_wifi_drive.ino**. Arduino compiles the other files in this folder automatically.
2. Open the **wifi_credentials.h** tab. Use the credentials for the same router or hotspot as your control device. Turn on the 2.4 GHz network and connect the control device to it. A Windows PC can also host the hotspot itself.
3. Use **esp32 by Espressif Systems 3.x** in Boards Manager. This joystick version compiled with **3.3.3**. If your joystick sketch already builds with a 3.x release, use that installation. The ESP32 package supplies Wi-Fi, the web server, PWM, encoder counting and I²C. Both ToF sensors use the included `tof.cpp` over `Wire`. You can go straight to **Verify** once the board settings are correct. [Espressif 3.x PWM changes](https://docs.espressif.com/projects/arduino-esp32/en/latest/migration_guides/2.x_to_3.0.html#ledc)

   For a first-time board installation, add the following line under **File → Preferences → Additional Boards Manager URLs**, then install the ESP32 package in Boards Manager. [Espressif installation guide](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html)

   ```text
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```

4. Select **Tools → Board → esp32 → ESP32S3 Dev Module**. Set the Tools options for this PCB as shown below. These choices match the board profile in the team's field guide. [Espressif board definitions for 3.3.3](https://github.com/espressif/arduino-esp32/blob/3.3.3/boards.txt)

   | Tools menu | Select |
   | --- | --- |
   | USB Mode | Hardware CDC and JTAG |
   | USB CDC On Boot | Enabled |
   | Upload Mode | UART0 / Hardware CDC |
   | Flash Size | 16MB (128Mb) |
   | Flash Mode | DIO 80MHz |
   | Partition Scheme | 16M Flash (3MB APP/9.9MB FATFS) |
   | PSRAM | Disabled |

5. Stop the car and raise the wheels. Supply the assembled v0.4 mainboard with its normal power and connect a **USB-C data cable** to its programming port. Under **Tools → Port**, select the COM port that appears when you plug it in. Close other serial programs using this port.
6. Click **Verify** (checkmark), then **Upload** (right arrow). Wait for the upload to finish. If it stalls at `Connecting…`, hold **BOOT**, tap and release **RESET/EN**, then release **BOOT**. Reselect the port if it changes and upload again. After a manual download-mode upload, tap **RESET/EN** once with BOOT released. [Espressif ESP32-S3 USB instructions](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/establish-serial-connection.html)

## Confirm that the robot is running

1. Open **Tools → Serial Monitor**, select **115200 baud** and look for `WIFI state=… ip=… mac=…`, printed about every two seconds. Use the current nonzero IP after the board joins Wi-Fi. An IP of `0.0.0.0` means it has not yet obtained an address. Check the hotspot band, name and password if this persists.
2. From a device on the same network, open `http://<mainboard-IP>/status`, replacing the placeholder with that IP. A stopped car reports `"motion":"stopped"`, `"run":0` and `"pwm":[0,0]`. Before driving, check `driver_ok` and `battery_mv`. Arming requires both fault inputs high and at least **6300 mV** reported.
3. Open `http://<mainboard-IP>/`. With the wheels still raised, briefly push the stick straight up, then release. Check both wheel directions and confirm that `run` and both PWM values return to zero. If a command is refused or motion stops, check `last_stop`, the battery estimate and the driver fault flag.
4. To check the two distance sensors, park the car and face a flat target toward the left sensor. Move the target from about 200 mm to 400 mm while keeping the right sensor aimed at a fixed surface. The left distance tile should follow the target and display **Valid**. Repeat on the right. A reading older than one second is marked stale. Invalid samples show the optical status code. A UWB tile shows the most recent complete text line and its age, or **Waiting for data** before the first message.

## How the firmware works

| Part | Behavior | Where to look |
| --- | --- | --- |
| Joystick | Each hold obtains a drive token. The page sends the current horizontal and vertical deflection about 80 ms after each command reply. The inner 12% of stick travel is neutral. Release, loss of focus, or Stop ends the gesture. | Browser home page |
| Motors | The supervisor checks every ~5 ms. The left and right wheel commands are throttle plus steering and throttle minus steering, scaled together to the PWM cap. Enabling the bridge or changing a wheel direction starts from zero PWM, waits 12 ms, then ramps the duty limit over 80 ms. An unrenewed command expires after 450 ms. Low battery, driver faults and Wi-Fi loss stop the drive. | `/status` → `motion`, `run`, `pwm`, `last_stop`, `driver_ok` |
| Wheel encoders | Hardware counters read both quadrature signals for each wheel. The signed counts reset at the configured ±30,000 limits and on reboot. They are reported as feedback for the operator. | `/status` → `encoders` in left/right order |
| Battery | Reads the ADC on GPIO4 and applies the board's nominal 5× divider correction. | `/status` → `battery_mv` |
| ToF sensors | Releases one sensor at a time on SDA GPIO8 / SCL GPIO9. The 7-bit addresses are 0x31 left and 0x32 right. Both use a 100 ms continuous ranging budget. Initialization prints one line per side with `ready=1` for success. A missing sensor is held in shutdown while the other side is initialized. Side 0 is left and side 1 is right. For a bench distance reading, look for a positive `mm` with `status=0` and `err=0`. | Page and `/status` → `tof`. Serial Monitor → `TOF side=0` and `TOF side=1` |
| UWB modules | Reads the two 115200-baud UARTs and forwards complete printable lines. A compatible configured anchor is needed for tag-to-anchor range reports. | Page and `/status` → `uwb`. Serial Monitor → `J14 RX` (left) and `J15 RX` (right) |

## Find the code

| File | What it contains |
| --- | --- |
| `mainboard_wifi_drive.ino` | Arduino's `setup()` and `loop()`, Wi-Fi connection, IP reporting and main polling loop |
| `drive.cpp` / `drive.h` | Motor pins and limits, independent supervisor, HTTP commands and status |
| `controls.h` | HTML, CSS and JavaScript served to the operator's browser |
| `peripherals.cpp` / `peripherals.h` | Encoder counting, ToF initialization and UWB serial logging |
| `tof.cpp` / `tof.h` | Local Wire-based driver for sensor setup, data readiness, range in millimetres and optical status |
| `wifi_credentials.h` | Editable network name and password |
