"""LAN HTTP transport for the integrated boards."""
import http.client
from urllib.parse import urlencode


LINK_ERRORS = (OSError, http.client.HTTPException, ValueError, KeyError, RuntimeError)


class BoardHTTPError(RuntimeError):
    def __init__(self, method, host, path, status, body):
        self.status, self.path = status, path
        super().__init__(f"{method} {host}{path} returned HTTP {status} {body}".rstrip())


def request(host, path, *, fields=None, timeout=.30):
    conn = http.client.HTTPConnection(host, timeout=timeout)
    try:
        headers = {"Connection": "close"}
        body = None
        if fields is not None:
            body = urlencode(fields)
            headers.update({"X-Car-Control": "1", "Content-Type": "application/x-www-form-urlencoded"})
        method = "GET" if fields is None else "POST"
        conn.request(method, path, body, headers)
        reply = conn.getresponse()
        if not 200 <= reply.status < 300:
            detail = reply.read(160).decode(errors="replace").strip()
            raise BoardHTTPError(method, host, path, reply.status, detail)
        raw = reply.read(16385)
        if len(raw) > 16384:
            raise ValueError("Oversized board reply")
        return raw.decode().strip()
    finally:
        conn.close()
