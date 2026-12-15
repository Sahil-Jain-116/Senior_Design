"""Public transport isolation, input validation and bounded-memory checks."""
import io
import json
import unittest
from unittest.mock import patch
import web_server as web


class Client:
    def __init__(self):
        self.cookie = ''

    def request(self, path, data=None, origin=None):
        body = json.dumps(data).encode() if data is not None else b''
        env = {'PATH_INFO': path, 'REQUEST_METHOD': 'POST' if data is not None else 'GET',
               'wsgi.input': io.BytesIO(body), 'CONTENT_LENGTH': str(len(body)),
               'CONTENT_TYPE': 'application/json', 'HTTP_COOKIE': self.cookie,
               'HTTP_ORIGIN': origin or web.PUBLIC_ORIGIN}
        response = {}
        def start(status, headers):
            response.update(status=int(status.split()[0]), headers=dict(headers))
        raw = b''.join(web.application(env, start))
        self.cookie = response['headers'].get('Set-Cookie', self.cookie).split(';')[0]
        return response['status'], json.loads(raw)


class WebTests(unittest.TestCase):
    def setUp(self):
        web.SESSIONS.clear(); web.CREATIONS.clear()

    def test_visitors_cannot_reset_or_stop_each_other(self):
        a,b = Client(),Client()
        _,initial = a.request('/api/state')
        b.request('/api/state')
        self.assertNotEqual(a.cookie,b.cookie)
        self.assertEqual(a.request('/api/reset',{'scenario':'straight'})[0],200)
        self.assertEqual(a.request('/api/step', {'steps': 5})[0],200)
        a.request('/api/stop', {})
        _,other = b.request('/api/state')
        self.assertEqual(other['time'],0)
        self.assertNotEqual(other['state'],'SAFE_STOP')
        b.request('/api/reset',initial['config'])
        self.assertEqual(a.request('/api/state')[1]['state'],'SAFE_STOP')

    def test_browser_throttle_and_input_validation(self):
        c=Client();config=c.request('/api/state')[1]['config'];config['scenario']='gamepad'
        c.request('/api/reset',config)
        pad={'connected':True,'axes':[0,0,0,0],'triggers':[0,0],
             'buttons':dict(a=False,b=False,rb=False,start=False)}
        self.assertEqual(c.request('/api/step',{'steps':2,'gamepad':pad})[0],200)
        pad['triggers'][1]=.5
        status,s=c.request('/api/step',{'steps':2,'gamepad':pad})
        self.assertEqual(status,200);self.assertGreater(s['manual']['v'],0)
        self.assertLess(s['manual']['v'],.3)
        pad['axes'][0]=float('nan')
        self.assertEqual(c.request('/api/step',{'steps':2,'gamepad':pad})[0],400)
        self.assertEqual(c.request('/api/step',{'steps':2})[0],400)

    def test_keyboard_is_ready_without_a_physical_gamepad(self):
        c=Client();initial=c.request('/api/state')[1]
        self.assertEqual(initial['config']['scenario'],'keyboard')
        pad={'connected':True,'axes':[0,0,0,0],'triggers':[0,0],
             'buttons':dict(a=False,b=False,rb=False,start=False)}
        self.assertEqual(c.request('/api/step',{'steps':2,'resume':True,'gamepad':pad})[0],200)
        pad['triggers'][1]=.65
        _,s=c.request('/api/step',{'steps':2,'gamepad':pad})
        self.assertGreater(s['manual']['v'],0)
        self.assertFalse(s['following_enabled'])
        self.assertTrue(c.request('/api/following',{'enabled':True})[1]['following_enabled'])

    def test_origin_and_static_boundaries(self):
        c=Client()
        self.assertEqual(c.request('/api/reset',{},origin='https://other.example')[0],403)
        for path in ('/../server.py','/.env','/api/missing'):
            self.assertEqual(c.request(path)[0],404)
        self.assertFalse(web.SESSIONS)

    def test_camera_assets_and_local_connection_policy_are_scoped(self):
        def fetch(path):
            result = {}
            body = b''.join(web.application({'PATH_INFO':path, 'REQUEST_METHOD':'GET'},
                lambda status, headers: result.update(status=status, headers=dict(headers))))
            return result, body
        for path in ('/camera/', '/camera', '/camera/app.js', '/camera/protocol.js',
                     '/camera/usb.bundle.js', '/camera/style.css', '/camera/NOTICE.txt',
                     '/camera/scrcpy-server-v5.0.1', '/camera/download/Camera-Bridge-Windows.zip'):
            response, body = fetch(path)
            self.assertEqual(response['status'], '200 OK', path)
            self.assertGreater(len(body), 100)
            self.assertIn('http://127.0.0.1:8767', response['headers']['Content-Security-Policy'])
        response, body = fetch('/camera/download/Camera-Bridge-Windows.zip')
        self.assertTrue(body.startswith(b'PK'))
        self.assertEqual(response['headers']['Content-Type'], 'application/zip')
        self.assertNotIn('127.0.0.1', fetch('/')[0]['headers']['Content-Security-Policy'])
        for path in ('/camera/../web_server.py', '/camera_bridge/server.py', '/camera/download/adbkey'):
            self.assertTrue(fetch(path)[0]['status'].startswith('404'))
        self.assertFalse(web.SESSIONS)

    def test_expired_sessions_and_capacity(self):
        a=Client();a.request('/api/state');old=a.cookie
        for session in web.SESSIONS.values():session.touched-=web.IDLE_SECONDS+1
        a.request('/api/state');self.assertNotEqual(old,a.cookie)
        with patch.object(web,'MAX_SESSIONS',1):
            self.assertEqual(Client().request('/api/state')[0],503)

    def test_export_history_is_bounded_and_identified(self):
        c=Client();c.request('/api/state');session=next(iter(web.SESSIONS.values()))
        session.sim.measurements.extend([{}]*6000)
        session.sim.manual_samples.extend([{}]*2000)
        web.trim_history(session.sim)
        self.assertEqual(len(session.sim.measurements),5000)
        self.assertEqual(len(session.sim.manual_samples),1500)
        self.assertTrue(c.request('/api/export')[1]['history_limited'])


if __name__=='__main__':
    unittest.main()
