ECE445 Camera Bridge for Windows x64

1. Extract the entire ZIP into a writable folder.
2. Double-click Start Camera Bridge.cmd. Python installation is not required.
3. On the opened https://ece445.xpsxp.org/camera/?mode=wifi page, choose Wi-Fi.
4. Keep the phone and computer on the same Wi-Fi. Connect the USB cable and
   enable USB debugging on the phone. Allow this computer on the phone.
5. Click Enable Wi-Fi from USB. The detected phone IP fills in automatically.
6. Unplug the cable, then click Connect Wi-Fi phone. Start with 720p / 30 fps.

To switch computers, run this package on the new Windows computer. Authorize
the new computer with the USB cable and repeat Enable Wi-Fi from USB. An IP
address alone does not authorize ADB. Some campus networks isolate clients;
use a shared trusted Wi-Fi network or hotspot that allows device-to-device
traffic. The port defaults to 5555. Repeat setup after restarting the phone.

To stop: click Disconnect, then double-click Stop Camera Bridge.cmd.
To use browser USB directly: disconnect the Wi-Fi preview, close scrcpy and
Android Studio, run Stop ADB for Browser USB.cmd, then select USB on the site.
Direct USB requires Chrome/Edge and an ADB-compatible Windows driver; it is
experimental and has not completed an end-to-end hardware test in this build.

This package binds only to 127.0.0.1:8767. It accepts the ECE445 website and
the documented local development origins. Video is decoded locally in the
browser and is not uploaded to the website. The phone camera is separate
from the following simulator, which still uses simulated sensor data.

Windows may show a reputation prompt for this unsigned student demo package.
The source and build instructions are in simulator/camera_bridge in
https://github.com/UILPX/ECE445/tree/UILPX . No administrator rights are needed
to run the bridge. A phone USB driver, if missing, is a separate requirement.

Read bridge-error.log if startup fails. Close other copies if port 8767 is
already in use. Allow local-network access when the browser asks.

Included components: CPython, PyInstaller runtime, Android Debug Bridge and
scrcpy 5.0.1 server. License texts are in the licenses folder.
