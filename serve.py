#!/usr/bin/env python3
"""Static server for the site.

Serves only files under ./public, answers GET and HEAD, on loopback, with strict security headers.
One extra route, POST /_deploy, lets CI trigger an update: the request must carry an HMAC-SHA256 signature
made with the shared deploy secret and a timestamp less than five minutes old. Without a secret configured,
the route does not exist.

Run: python3 serve.py   (PORT=8796 by default)
Deploy hook: DEPLOY_SECRET_FILE=<file with the secret>  DEPLOY_CMD=<command to run, default deploy/pull.sh>
"""

import hashlib
import hmac
import mimetypes
import os
import posixpath
import shlex
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.realpath(os.path.join(HERE, "public"))
PORT = int(os.environ.get("PORT", "8796"))
DEPLOY_CMD = os.environ.get("DEPLOY_CMD", f"/bin/sh {shlex.quote(os.path.join(HERE, 'deploy', 'pull.sh'))}")
MAX_SKEW = 300  # seconds a signed deploy request stays valid
MIN_INTERVAL = 20  # seconds between two deploys

for mime, ext in (("image/webp", ".webp"), ("image/avif", ".avif"), ("text/plain", ".txt")):
    mimetypes.add_type(mime, ext)

CSP = (
    "default-src 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'"
)
NOT_FOUND = (
    b"<!doctype html><meta charset=utf-8><title>Not found</title>"
    b"<p style='font:16px system-ui;margin:3rem'>Nothing here. <a href='/'>Go to the front page</a>.</p>"
)
TEXT_TYPES = ("application/javascript", "application/json", "image/svg+xml")


class DeployGate:
    """Lets one deploy start every MIN_INTERVAL seconds, across request threads."""

    def __init__(self, interval: float = MIN_INTERVAL):
        self._interval = interval
        self._lock = threading.Lock()
        self._last = 0.0

    def try_start(self) -> bool:
        with self._lock:
            now = time.time()
            if now - self._last < self._interval:
                return False
            self._last = now
            return True


DEPLOY_GATE = DeployGate()


def deploy_secret() -> bytes | None:
    path = os.environ.get("DEPLOY_SECRET_FILE")
    if not path or not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        secret = f.read().strip()
    return secret or None


def signature(secret: bytes, timestamp: str, body: bytes) -> str:
    return hmac.new(secret, timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()


def resolve(raw_path: str) -> str | None:
    """Map a request path to a file under ROOT, or None when it is missing or outside ROOT."""
    path = posixpath.normpath(urllib.parse.unquote(raw_path.split("?", 1)[0].split("#", 1)[0]))
    if path in ("/", "."):
        path = "/index.html"
    full = os.path.realpath(os.path.join(ROOT, path.lstrip("/")))
    inside = full.startswith(ROOT + os.sep)
    if inside and os.path.isfile(full) and not os.path.basename(full).startswith("."):
        return full
    return None


class Handler(BaseHTTPRequestHandler):
    server_version = "site"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.serve(with_body=True)

    def do_HEAD(self):
        self.serve(with_body=False)

    def do_POST(self):
        if urllib.parse.urlsplit(self.path).path != "/_deploy" or deploy_secret() is None:
            self.send_error(501, "Unsupported method")
            return
        self.deploy()

    def reply(self, code: int, text: str):
        data = (text + "\n").encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def deploy(self):
        secret = deploy_secret()
        length = int(self.headers.get("Content-Length") or 0)
        if length > 256:
            self.reply(413, "too large")
            return
        body = self.rfile.read(length)
        ts = self.headers.get("X-Deploy-Timestamp", "")
        sig = self.headers.get("X-Deploy-Signature", "")
        if not ts.isdigit() or abs(time.time() - int(ts)) > MAX_SKEW:
            self.reply(403, "stale or missing timestamp")
            return
        if not secret or not hmac.compare_digest(sig, signature(secret, ts, body)):
            self.reply(403, "bad signature")
            return
        if not DEPLOY_GATE.try_start():
            self.reply(429, "deploy already running")
            return
        # detached, so a server restart done by the deploy script does not kill it
        subprocess.Popen(shlex.split(DEPLOY_CMD), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: S603
        self.reply(202, "deploy started")

    def serve(self, with_body: bool):
        full = resolve(self.path)
        if full:
            with open(full, "rb") as f:
                data = f.read()
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        else:
            data, ctype = NOT_FOUND, "text/html"
        if ctype.startswith("text/") or ctype in TEXT_TYPES:
            ctype += "; charset=utf-8"
        fresh = not full or full.endswith((".html", ".txt"))
        self.send_response(200 if full else 404)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache" if fresh else "public, max-age=3600")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Strict-Transport-Security", "max-age=31536000")
        self.end_headers()
        if with_body:
            self.wfile.write(data)

    def log_message(self, fmt, *args):
        ip = (self.headers.get("CF-Connecting-IP") if self.headers else None) or self.client_address[0]
        sys.stdout.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {ip} {fmt % args}\n")
        sys.stdout.flush()


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
