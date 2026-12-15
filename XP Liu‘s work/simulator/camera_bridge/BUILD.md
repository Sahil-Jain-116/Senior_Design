# Camera workspace

The public WSGI app serves `/camera/` and its explicit static asset allowlist.
Camera traffic never passes through the public server. WebUSB uses a bundled
Tango ADB client; Wi-Fi uses the loopback bridge on port 8767. The bridge only
accepts the production origin and local development origins on 8765/8766.

The following simulator remains independent; there is no camera-to-controller
integration in this release. Tested hardware: Xiaomi 23049RAD8C, Android 15,
Wi-Fi ADB, 1280x720 H.264 at approximately 30 displayed FPS in Edge.
Direct browser USB still requires an end-to-end hardware check.

## Browser bundle

From `simulator/camera_web`, run `pnpm install --frozen-lockfile`, then
`pnpm run build`. Commit the generated `static/camera/usb.bundle.js` alongside
its sources and lockfile. `static/camera/scrcpy-server-v5.0.1` is the unmodified
official scrcpy 5.0.1 server. Preserve its Apache-2.0 license and Tango notices.

## Windows portable bridge

Use Python 3.12 x64 in an isolated build environment with PyInstaller 6.22.3:

```
python -m PyInstaller --noconfirm --onefile --name camera-bridge server.py
```

Put `dist/camera-bridge.exe`, the launcher CMD/PowerShell files, and README.txt
at the ZIP root. Add `scrcpy/adb.exe`, `scrcpy/AdbWinApi.dll`,
`scrcpy/AdbWinUsbApi.dll`, and `scrcpy/scrcpy-server` from the official scrcpy
5.0.1 Windows distribution. Include the licenses directory. Publish as
`static/camera/download/Camera-Bridge-Windows.zip`. It contains no user keys,
phone data, configuration, or ADB authorization state.

For source development, set `SCRCPY_DIR` to the extracted scrcpy directory and
run `python server.py`. Launch `python web_server.py` from the simulator root
and open `http://127.0.0.1:8766/camera/`. Do not start an ADB server while
testing direct browser USB, because it claims the same USB interface.

Run `python -m unittest discover -s tests` from the simulator directory and
`node --test tests/test_camera_protocol.mjs`. Bridge tests run separately with
`python -m unittest discover -s camera_bridge -p test_*.py`; the Linux website
image does not contain the Windows bridge source or executable runtime.
