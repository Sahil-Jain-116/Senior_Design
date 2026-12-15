"""Public WSGI demo: bounded, isolated browser sessions; no physical robot IO."""
from collections import OrderedDict, deque
from dataclasses import asdict
from http.cookies import SimpleCookie
import csv
import io
import json
import math
import os
from pathlib import Path
import secrets
import threading
import time

from model import Config
from simulation import Simulation

PUBLIC_ORIGIN = os.environ.get('PUBLIC_ORIGIN', 'https://ece445.xpsxp.org').rstrip('/')
STATIC = Path(__file__).parent / 'static'
MAX_SESSIONS = 16
IDLE_SECONDS = 1200
SESSIONS = OrderedDict()
POOL_LOCK = threading.Lock()
CREATIONS = OrderedDict()


class Session:
    def __init__(self):
        self.sim = Simulation(Config(scenario='keyboard',leader_speed=.30, max_wheel_speed=.50, gamepad_turn_rate=1.2))
        self.lock = threading.Lock()
        self.touched = time.monotonic()
        self.tokens = 60.
        self.rate_at = self.touched


def session_for(environ):
    cookies = SimpleCookie()
    try:
        cookies.load(environ.get('HTTP_COOKIE', ''))
    except Exception:
        pass
    sid = cookies['convoy_session'].value if 'convoy_session' in cookies else ''
    now = time.monotonic()
    with POOL_LOCK:
        for key in list(SESSIONS):
            if now - SESSIONS[key].touched > IDLE_SECONDS:
                del SESSIONS[key]
        if sid in SESSIONS:
            session = SESSIONS[sid]
            session.touched = now
            return session, None
        if len(SESSIONS) >= MAX_SESSIONS:
            raise RuntimeError('Demo is busy. Please try again later.')
        # The trusted tunnel forwards the visitor IP; the origin is loopback-only.
        ip = environ.get('HTTP_CF_CONNECTING_IP', environ.get('REMOTE_ADDR', 'local'))
        stamps = CREATIONS.setdefault(ip, deque())
        while stamps and now - stamps[0] > 60:
            stamps.popleft()
        if len(stamps) >= 6:
            raise RuntimeError('Too many new sessions. Please wait a minute.')
        stamps.append(now)
        CREATIONS.move_to_end(ip)
        while len(CREATIONS) > 1024:
            CREATIONS.popitem(last=False)
        sid = secrets.token_urlsafe(32)
        session = SESSIONS[sid] = Session()
        return session, sid


def input_packet(value):
    if not isinstance(value, dict) or not isinstance(value.get('connected'), bool):
        raise ValueError('Invalid controller input')
    axes, triggers, buttons = value.get('axes'), value.get('triggers'), value.get('buttons')
    for items, size, low in ((axes, 4, -1), (triggers, 2, 0)):
        if not isinstance(items, list) or len(items) != size or any(
                type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= 1 for x in items):
            raise ValueError('Invalid controller input')
    if not isinstance(buttons, dict) or any(not isinstance(buttons.get(k), bool) for k in ('a', 'b', 'rb', 'start')):
        raise ValueError('Invalid controller buttons')
    return {'connected': value['connected'], 'axes': axes, 'triggers': triggers,
            'buttons': {k: buttons[k] for k in ('a', 'b', 'rb', 'start')}}


def trim_history(sim):
    # Bound retained memory without changing filter history or controller state.
    for values, maximum in ((sim.logs, 1500), (sim.measurements, 5000),
                            (sim.manual_samples, 1500), (sim.events, 200),
                            (sim.moving_errors, 1500), *[(p, 1500) for p in sim.paths]):
        if len(values) > maximum:
            del values[:-maximum]


def application(environ, start_response):
    path = environ.get('PATH_INFO', '/')
    method = environ.get('REQUEST_METHOD', 'GET')
    sid = None

    def respond(value, status='200 OK', mime='application/json; charset=utf-8'):
        body = value if isinstance(value, bytes) else json.dumps(value, allow_nan=False).encode()
        headers = [('Content-Type', mime), ('Content-Length', str(len(body))),
                   ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
                   ('Referrer-Policy', 'same-origin'),
                   ('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'" + (" http://127.0.0.1:8767" if path == '/camera' or path.startswith('/camera/') else "") + "; img-src 'self' data:; object-src 'none'; frame-ancestors 'self'; base-uri 'self'")]
        if sid:
            secure = '; Secure' if PUBLIC_ORIGIN.startswith('https:') else ''
            headers.append(('Set-Cookie', f'convoy_session={sid}; Path=/; HttpOnly; SameSite=Strict{secure}'))
        start_response(status, headers)
        return [body]

    try:
        if method not in ('GET', 'POST'):
            return respond({'error': 'Method not allowed'}, '405 Method Not Allowed')
        if path == '/healthz' and method == 'GET':
            return respond({'status': 'ok'})
        if not path.startswith('/api/'):
            files = {'/': ('index.html', 'text/html'), '/index.html': ('index.html', 'text/html'),
                     '/app.js': ('app.js', 'text/javascript'), '/i18n.js': ('i18n.js', 'text/javascript'),
                     '/browser-input.js': ('browser-input.js', 'text/javascript'), '/style.css': ('style.css', 'text/css')}
            files.update({'/camera': ('camera/index.html', 'text/html'),
                          '/camera/': ('camera/index.html', 'text/html')})
            for name, mime in {'app.js':'text/javascript', 'protocol.js':'text/javascript',
                               'usb.bundle.js':'text/javascript', 'style.css':'text/css',
                               'NOTICE.txt':'text/plain', 'scrcpy-server-v5.0.1':'application/octet-stream',
                               'download/Camera-Bridge-Windows.zip':'application/zip'}.items():
                files['/camera/' + name] = ('camera/' + name, mime)
            if path not in files or method != 'GET':
                return respond({'error': 'Not found'}, '404 Not Found')
            name, mime = files[path]
            return respond((STATIC / name).read_bytes(), mime=mime + ('; charset=utf-8' if mime.startswith('text/') else ''))
        if method == 'GET' and path == '/api/capabilities':
            return respond({'input_source': 'browser', 'isolated_sessions': True, 'history_seconds': 150})
        if method == 'POST':
            origin = environ.get('HTTP_ORIGIN')
            if (origin and origin != PUBLIC_ORIGIN) or environ.get('HTTP_SEC_FETCH_SITE') == 'cross-site':
                return respond({'error': 'Cross-origin writes are disabled'}, '403 Forbidden')
            if 'application/json' not in environ.get('CONTENT_TYPE', ''):
                raise ValueError('JSON required')
            size = int(environ.get('CONTENT_LENGTH', '0'))
            if not 0 < size < 65536:
                raise ValueError('Invalid request size')
            data = json.loads(environ['wsgi.input'].read(size))
            if not isinstance(data, dict):
                raise ValueError('JSON object required')
        valid_get = {'/api/state', '/api/export', '/api/csv'}
        valid_post = {'/api/reset', '/api/step', '/api/disarm', '/api/following', '/api/stop', '/api/fault'}
        if path not in (valid_get if method == 'GET' else valid_post):
            return respond({'error': 'Not found'}, '404 Not Found')
        session, sid = session_for(environ)
        with session.lock:
            now = time.monotonic()
            session.tokens = min(60., session.tokens + (now - session.rate_at) * 40)
            session.rate_at = now
            if session.tokens < 1:
                return respond({'error': 'Please slow down.'}, '429 Too Many Requests')
            session.tokens -= 1
            sim = session.sim
            if method == 'GET':
                if path == '/api/export':
                    return respond({'config': asdict(sim.cfg), 'events': sim.events, 'samples': sim.logs,
                                    'measurements': sim.measurements, 'manual_inputs': sim.manual_samples,
                                    'metrics': sim.metrics, 'schema': 2, 'history_limited': True})
                if path == '/api/csv':
                    stream = io.StringIO()
                    if sim.logs:
                        writer = csv.DictWriter(stream, fieldnames=sim.logs[0].keys())
                        writer.writeheader(); writer.writerows(sim.logs)
                    return respond(stream.getvalue().encode(), mime='text/csv; charset=utf-8')
            elif path == '/api/reset':
                sim = session.sim = Simulation(Config(**data).validate())
            elif path == '/api/step':
                steps = data.get('steps', 1)
                if type(steps) is not int or not 1 <= steps <= 100:
                    raise ValueError('steps must be an integer from 1 to 100')
                if sim.cfg.scenario in ('gamepad','keyboard'):
                    packet = input_packet(data.get('gamepad'))
                    if data.get('resume'):
                        sim.disarm_gamepad()
                    sim.set_gamepad(packet)
                    steps = min(steps, 5)
                sim.step(steps)
                trim_history(sim)
            elif path == '/api/disarm':
                sim.disarm_gamepad()
            elif path == '/api/stop':
                sim.emergency_stop()
            elif path == '/api/following':
                if not isinstance(data.get('enabled'), bool):
                    raise ValueError('enabled must be boolean')
                sim.set_following(data['enabled'])
            elif path == '/api/fault':
                name = data.get('name')
                if name not in sim.faults or not isinstance(data.get('enabled'), bool):
                    raise ValueError('Invalid fault')
                sim.faults[name] = data['enabled']
                sim.event('INJECT', f'{name}: {data["enabled"]}')
            return respond(sim.snapshot())
    except RuntimeError as exc:
        return respond({'error': str(exc)}, '503 Service Unavailable')
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        return respond({'error': str(exc)}, '400 Bad Request')


if __name__ == '__main__':
    from wsgiref.simple_server import make_server
    make_server('127.0.0.1', 8766, application).serve_forever()
