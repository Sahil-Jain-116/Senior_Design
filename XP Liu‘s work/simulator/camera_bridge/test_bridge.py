"""Bridge protocol boundaries and loopback request authentication."""
import http.client
import json
import socket
import struct
import threading
import unittest
from unittest.mock import patch
import server as bridge


class BridgeTests(unittest.TestCase):
    def test_endpoint_does_not_accept_public_hosts_or_command_input(self):
        self.assertEqual(bridge.endpoint('10.0.0.83',5555),'10.0.0.83:5555')
        for ip,port in [('127.0.0.1',5555),('8.8.8.8',5555),('example.com',5555),('10.0.0.1; echo key',5555),('10.0.0.1',True),('10.0.0.1',65536)]:
            with self.assertRaises(ValueError):bridge.endpoint(ip,port)

    def test_session_header_has_no_payload_and_next_packet_is_preserved(self):
        a,b=socket.socketpair()
        self.addCleanup(a.close);self.addCleanup(b.close)
        a.sendall(struct.pack('>III',0x80000000,1280,720)+struct.pack('>QI',bridge.KEY|42,3)+b'abc')
        flags,header,payload=bridge.read_packet(b)
        self.assertTrue(flags&bridge.SESSION);self.assertEqual(payload,b'')
        flags,header,payload=bridge.read_packet(b)
        self.assertEqual(flags,bridge.KEY|42);self.assertEqual(payload,b'abc')

    def test_origin_host_and_write_token_checks(self):
        service=bridge.ThreadingHTTPServer(('127.0.0.1',0),bridge.Handler)
        service.app=bridge.CameraApp();service.daemon_threads=True
        thread=threading.Thread(target=service.serve_forever,daemon=True);thread.start()
        self.addCleanup(service.server_close);self.addCleanup(service.shutdown)
        def request(path,method='GET',headers=None,body=None):
            client=http.client.HTTPConnection('127.0.0.1',service.server_port,timeout=3)
            client.request(method,path,body,headers or {})
            response=client.getresponse();status=response.status;raw=response.read();client.close()
            return status,raw
        self.assertEqual(request('/api/session',headers={'Origin':'https://evil.example'})[0],403)
        self.assertEqual(request('/api/session',headers={'Host':'evil.example'})[0],403)
        status,raw=request('/api/session',headers={'Origin':bridge.PUBLIC_ORIGIN})
        self.assertEqual(status,200);token=json.loads(raw)['token']
        self.assertEqual(request('/api/disconnect','POST',body='{}')[0],403)
        with patch.object(service.app,'disconnect',return_value={'state':'disconnected'}) as stop:
            self.assertEqual(request('/api/disconnect','POST',{'X-Camera-Token':token},'{}')[0],200)
            stop.assert_called_once()


if __name__=='__main__':unittest.main()
