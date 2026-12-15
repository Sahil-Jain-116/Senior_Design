"""Loopback-only browser camera bridge for the bundled scrcpy 5.0.1 server."""
from __future__ import annotations

import argparse
import collections
import ipaddress
import json
import os
from pathlib import Path
import queue
import re
import secrets
import socket
import struct
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
import webbrowser

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT.parent / 'static' / 'camera'
BIN = Path(os.environ.get('SCRCPY_DIR', str(Path(sys.executable).parent / 'scrcpy' if getattr(sys, 'frozen', False) else ROOT / 'scrcpy')))
ADB = BIN / 'adb.exe'
SERVER = BIN / 'scrcpy-server'
VERSION = '5.0.1'
PROFILES = {'720p30': (1280, 720, 30, 4_000_000),
            '1080p30': (1920, 1080, 30, 8_000_000),
            '1080p60': (1920, 1080, 60, 10_000_000),
            '4k30': (3840, 2160, 30, 20_000_000)}
SESSION, CONFIG, KEY = 1 << 63, 1 << 62, 1 << 61
MAX_PACKET = 16 * 1024 * 1024
CREATE_FLAGS = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
PUBLIC_ORIGIN = 'https://ece445.xpsxp.org'


def adb(*args, timeout=12):
    result = subprocess.run([str(ADB), *args], capture_output=True, text=True,
                            encoding='utf-8', errors='replace', timeout=timeout,
                            creationflags=CREATE_FLAGS)
    output = (result.stdout + result.stderr).strip()
    if result.returncode:
        raise RuntimeError(output or 'ADB command failed')
    return output


def devices():
    result = []
    for line in adb('devices', '-l').splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and not line.startswith('*'):
            model = next((p[6:] for p in parts[2:] if p.startswith('model:')), '')
            result.append({'serial': parts[0], 'state': parts[1], 'model': model,
                           'usb': ':' not in parts[0] and not parts[0].startswith('adb-')})
    return result


def endpoint(ip, port):
    address = ipaddress.IPv4Address(str(ip).strip())
    # This tool connects only to devices on a local network.
    if not (address.is_private and not address.is_loopback and not address.is_unspecified
            and not address.is_multicast and not address.is_reserved):
        raise ValueError('Enter the phone\'s local Wi-Fi IPv4 address.')
    if isinstance(port, bool) or not str(port).isdigit() or not 1 <= int(port) <= 65535:
        raise ValueError('Port must be between 1 and 65535.')
    return f'{address}:{int(port)}'


def validate_options(data):
    mode = data.get('mode', 'wifi')
    if mode not in ('wifi', 'usb'):
        raise ValueError('Unknown connection mode.')
    profile = data.get('profile', '720p30')
    camera = str(data.get('camera', '0'))
    if profile not in PROFILES or camera not in ('0', '1', 'back', 'front'):
        raise ValueError('Unknown camera or video profile.')
    address = endpoint(data.get('ip', ''), data.get('port', 5555)) if mode == 'wifi' else None
    return {'mode': mode, 'address': address, 'profile': profile, 'camera': camera}


def recv_exact(sock, count):
    chunks = bytearray()
    while len(chunks) < count:
        part = sock.recv(count - len(chunks))
        if not part:
            raise EOFError('Phone video connection closed.')
        chunks.extend(part)
    return bytes(chunks)


def read_packet(sock):
    header = recv_exact(sock, 12)
    flags, length = struct.unpack('>QI', header)
    if flags & SESSION:
        return flags, header, b''
    if not 0 < length <= MAX_PACKET:
        raise ValueError('Invalid scrcpy video packet size.')
    return flags, header, recv_exact(sock, length)


class Session:
    def __init__(self, options):
        self.options = options
        self.id = secrets.token_hex(8)
        self.lock = threading.RLock()
        self.cancel = threading.Event()
        self.state = 'connecting'
        self.error = ''
        self.logs = collections.deque(maxlen=60)
        self.serial = ''
        self.model = ''
        self.width = self.height = self.frames = self.received = 0
        self.last_frame = 0.0
        self.viewer_last_seen = time.monotonic()
        self.started = time.monotonic()
        self.subscribers = set()
        self.session_packet = b''
        self.config_packet = b''
        self.sock = None
        self.process = None
        self.forward = None
        self.thread = threading.Thread(target=self.run, daemon=True)

    def log(self, message):
        with self.lock:
            self.logs.append({'time': time.strftime('%H:%M:%S'), 'text': message[-1000:]})

    def status(self):
        with self.lock:
            return {'id': self.id, 'state': self.state, 'error': self.error,
                    'serial': self.serial, 'model': self.model, 'width': self.width,
                    'height': self.height, 'frames': self.frames, 'bytes': self.received,
                    'last_frame_age': round(time.monotonic() - self.last_frame, 2) if self.last_frame else None,
                    'options': self.options, 'logs': list(self.logs)}

    def subscribe(self):
        q = queue.Queue(maxsize=48)
        with self.lock:
            if self.state not in ('connecting', 'streaming'):
                raise ValueError('No active camera stream.')
            if len(self.subscribers) >= 4:
                raise ValueError('At most four preview tabs can be open.')
            for packet in (self.session_packet, self.config_packet):
                if packet:
                    q.put_nowait(packet)
            self.subscribers.add(q)
        return q

    def publish(self, packet):
        with self.lock:
            for q in list(self.subscribers):
                try:
                    q.put_nowait(packet)
                except queue.Full:
                    self.subscribers.remove(q)
                    while not q.empty():
                        q.get_nowait()
                    q.put_nowait(None)

    def stop(self):
        self.cancel.set()
        if self.sock:
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.sock.close()
        if self.process and self.process.poll() is None:
            self.process.terminate()
        if self.thread.is_alive():
            self.thread.join(timeout=16)
        if self.thread.is_alive():
            raise RuntimeError('Previous connection is still closing. Please try again shortly.')

    def check_cancelled(self):
        if self.cancel.is_set():
            raise RuntimeError('Connection cancelled.')

    def run(self):
        remote = f'/data/local/tmp/ece445-camera-{self.id}.jar'
        try:
            opts = self.options
            if opts['mode'] == 'wifi':
                self.serial = opts['address']
                self.log('Connecting to ' + self.serial)
                message = adb('connect', self.serial)
                self.log(message)
            else:
                usb = [d for d in devices() if d['usb'] and d['state'] == 'device']
                if len(usb) != 1:
                    raise RuntimeError('Connect exactly one USB phone, unlock it and allow USB debugging.')
                self.serial = usb[0]['serial']
            self.check_cancelled()
            if adb('-s', self.serial, 'get-state') != 'device':
                raise RuntimeError('Phone is offline or USB debugging has not been authorized.')
            self.model = adb('-s', self.serial, 'shell', 'getprop', 'ro.product.model')
            self.check_cancelled()
            adb('-s', self.serial, 'push', str(SERVER), remote)
            self.check_cancelled()
            scid = secrets.randbelow(0x7fffffff)
            socket_name = f'scrcpy_{scid:08x}'
            self.forward = int(adb('-s', self.serial, 'forward', 'tcp:0', 'localabstract:' + socket_name))
            w, h, fps, bitrate = PROFILES[opts['profile']]
            args = ['-s', self.serial, 'shell', f'CLASSPATH={remote}', 'app_process', '/',
                    'com.genymobile.scrcpy.Server', VERSION, f'scid={scid:08x}',
                    'log_level=info', 'tunnel_forward=true', 'audio=false', 'control=false',
                    'video_source=camera', 'video_codec=h264', f'camera_size={w}x{h}',
                    f'camera_fps={fps}', f'video_bit_rate={bitrate}',
                    'video_codec_options=i-frame-interval=1', 'cleanup=true']
            args.append(('camera_facing=' if opts['camera'] in ('back', 'front') else 'camera_id=') + opts['camera'])
            self.process = subprocess.Popen([str(ADB), *args], stdout=subprocess.PIPE,
                                            stderr=subprocess.STDOUT, text=True, encoding='utf-8',
                                            errors='replace', creationflags=CREATE_FLAGS)
            def read_logs():
                for line in self.process.stdout:
                    if line.strip():
                        self.log(line.strip())
            threading.Thread(target=read_logs, daemon=True).start()
            deadline = time.monotonic() + 12
            while time.monotonic() < deadline:
                self.check_cancelled()
                if self.process.poll() is not None:
                    raise RuntimeError('Camera server exited. See device log below; try 720p / 30 fps.')
                candidate = None
                try:
                    candidate = socket.create_connection(('127.0.0.1', self.forward), timeout=0.7)
                    if recv_exact(candidate, 1) != b'\0':
                        raise ValueError('Invalid camera handshake.')
                    self.sock = candidate
                    break
                except (OSError, EOFError):
                    if candidate:
                        candidate.close()
                    self.cancel.wait(0.15)
            if self.sock is None:
                raise RuntimeError('Camera startup timed out. Unlock the phone and try 720p / 30 fps.')
            self.sock.settimeout(12)
            name = recv_exact(self.sock, 64).split(b'\0', 1)[0].decode('utf-8', errors='replace')
            codec = recv_exact(self.sock, 4)
            if codec != b'h264':
                raise RuntimeError('Phone did not start an H.264 video stream.')
            self.model = name or self.model
            self.log('Camera connected. Waiting for first video frame.')
            while not self.cancel.is_set():
                flags, header, payload = read_packet(self.sock)
                packet = header + payload
                with self.lock:
                    if flags & SESSION:
                        _, self.width, self.height = struct.unpack('>III', header)
                        self.session_packet = packet
                        self.config_packet = b''
                    elif flags & CONFIG:
                        self.config_packet = packet
                    else:
                        self.frames += 1
                        self.received += len(payload)
                        self.last_frame = time.monotonic()
                        self.state = 'streaming'
                    self.publish(packet)
                    if self.subscribers:
                        self.viewer_last_seen = time.monotonic()
                    elif time.monotonic() - self.viewer_last_seen > 30:
                        self.log('No browser preview is open; stopping the camera.')
                        self.cancel.set()
        except Exception as exc:
            if not self.cancel.is_set():
                with self.lock:
                    self.error = str(exc)
                    self.state = 'error'
                self.log(str(exc))
        finally:
            if self.sock:
                self.sock.close()
            if self.process:
                if self.process.poll() is None:
                    self.process.terminate()
                try:
                    self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=2)
            if self.forward is not None:
                try:
                    adb('-s', self.serial, 'forward', '--remove', f'tcp:{self.forward}', timeout=3)
                except Exception:
                    pass
            if self.serial:
                try:
                    adb('-s', self.serial, 'shell', 'rm', '-f', remote, timeout=3)
                except Exception:
                    pass
            self.publish(None)
            with self.lock:
                if self.cancel.is_set():
                    self.state = 'disconnected'


class CameraApp:
    def __init__(self):
        self.token = secrets.token_urlsafe(32)
        self.operation = threading.Lock()
        self.session = None

    def status(self):
        if self.session:
            return self.session.status()
        return {'state': 'disconnected', 'id': None, 'logs': [], 'frames': 0, 'bytes': 0}

    def connect(self, data):
        options = validate_options(data)
        with self.operation:
            if self.session:
                self.session.stop()
            self.session = Session(options)
            self.session.thread.start()
            return self.session.status()

    def disconnect(self):
        with self.operation:
            if self.session:
                self.session.stop()
        return self.status()

    def enable_wifi(self):
        with self.operation:
            if self.session and self.session.state in ('connecting', 'streaming'):
                raise ValueError('Disconnect the preview before enabling Wi-Fi over USB.')
            usb = [d for d in devices() if d['usb'] and d['state'] == 'device']
            if len(usb) != 1:
                raise ValueError('Connect exactly one USB phone and allow USB debugging on the phone.')
            serial = usb[0]['serial']
            output = adb('-s', serial, 'shell', 'ip', '-4', 'addr', 'show', 'wlan0')
            match = re.search(r'inet\s+(\d+\.\d+\.\d+\.\d+)/', output)
            if not match:
                raise ValueError('Phone has no Wi-Fi address. Connect it to the same Wi-Fi as this computer.')
            ip = match.group(1)
            endpoint(ip, 5555)
            message = adb('-s', serial, 'tcpip', '5555')
            return {'ip': ip, 'port': 5555, 'message': message}


class Handler(BaseHTTPRequestHandler):
    server_version = 'CameraPreview/1.0'

    def log_message(self, fmt, *args):
        pass

    @property
    def app(self):
        return self.server.app

    def allowed(self):
        hosts = {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}
        if self.headers.get('Host') not in hosts:
            self.send_error(403)
            return False
        origin = self.headers.get('Origin')
        if origin and origin not in {'http://' + h for h in hosts} | {PUBLIC_ORIGIN, 'http://127.0.0.1:8765', 'http://127.0.0.1:8766'}:
            self.send_error(403)
            return False
        return True

    def cors_headers(self):
        origin = self.headers.get('Origin')
        if origin:
            self.send_header('Access-Control-Allow-Origin', origin)
            self.send_header('Vary', 'Origin')

    def do_OPTIONS(self):
        if not self.allowed():
            return
        self.send_response(204)
        self.cors_headers()
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, X-Camera-Token')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def authenticated(self):
        if not secrets.compare_digest(self.headers.get('X-Camera-Token', ''), self.app.token):
            self.send_error(403)
            return False
        return True

    def respond(self, body, content_type='application/json; charset=utf-8', status=200):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.allowed():
            return
        path = urlsplit(self.path)
        streaming = False
        try:
            if path.path == '/':
                self.send_response(302)
                self.send_header('Location', PUBLIC_ORIGIN + '/camera/')
                self.end_headers()
            elif path.path in ('/camera/app.js', '/camera/style.css', '/camera/protocol.js'):
                kind = 'text/css' if path.path.endswith('.css') else 'text/javascript'
                self.respond((ASSETS / Path(path.path).name).read_bytes(), kind + '; charset=utf-8')
            elif path.path == '/api/health':
                self.respond({'app': 'ece445-camera-bridge', 'version': 1})
            elif path.path == '/api/session':
                self.respond({'token': self.app.token})
            elif path.path == '/api/status':
                self.respond(self.app.status())
            elif path.path == '/api/devices':
                if self.authenticated():
                    self.respond({'devices': devices()})
            elif path.path == '/api/stream':
                if not self.authenticated():
                    return
                current = self.app.session
                if not current or parse_qs(path.query).get('id', [''])[0] != current.id:
                    self.respond({'error': 'Stream changed. Reconnect preview.'}, status=409)
                    return
                q = current.subscribe()
                streaming = True
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Cache-Control', 'no-store')
                self.send_header('Connection', 'close')
                self.cors_headers()
                self.end_headers()
                self.connection.settimeout(8)
                try:
                    while True:
                        try:
                            packet = q.get(timeout=2)
                        except queue.Empty:
                            if current.state not in ('connecting', 'streaming'):
                                break
                            continue
                        if packet is None:
                            break
                        self.wfile.write(packet)
                        self.wfile.flush()
                finally:
                    with current.lock:
                        current.subscribers.discard(q)
            else:
                self.send_error(404)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass
        except Exception as exc:
            if not streaming:
                self.respond({'error': str(exc)}, status=400)

    def do_POST(self):
        if not self.allowed() or not self.authenticated():
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 4096:
                raise ValueError('Invalid request size.')
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError('Expected an object.')
            actions = {'/api/connect': lambda: self.app.connect(data),
                       '/api/disconnect': self.app.disconnect,
                       '/api/enable-wifi': self.app.enable_wifi}
            action = actions.get(self.path)
            if not action:
                self.send_error(404)
                return
            self.respond(action())
        except Exception as exc:
            self.respond({'error': str(exc)}, status=400)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8767)
    parser.add_argument('--open', action='store_true')
    args = parser.parse_args()
    if not ADB.is_file() or not SERVER.is_file():
        raise SystemExit('Missing scrcpy/adb.exe or scrcpy/scrcpy-server. Extract the entire bridge ZIP, or set SCRCPY_DIR.')
    app = CameraApp()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    server.daemon_threads = True
    server.app = app
    print(f'Camera preview: http://127.0.0.1:{args.port}', flush=True)
    if args.open:
        webbrowser.open(PUBLIC_ORIGIN + '/camera/?mode=wifi')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.disconnect()
        server.server_close()


if __name__ == '__main__':
    main()
