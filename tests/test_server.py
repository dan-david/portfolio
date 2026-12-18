"""The server serves the site, nothing outside public/, and strict headers."""

import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def base():
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "serve.py")],
        env={**os.environ, "PORT": str(port)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            urllib.request.urlopen(url + "/", timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    yield url
    proc.terminate()
    proc.wait(timeout=5)


def get(url):
    try:
        r = urllib.request.urlopen(url, timeout=5)
        return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def test_front_page(base):
    status, headers, body = get(base + "/")
    assert status == 200
    assert headers["Content-Type"].startswith("text/html")
    assert b"<title>Daniel David</title>" in body


@pytest.mark.parametrize("path", ["/serve.py", "/../serve.py", "/%2e%2e/serve.py", "/.git/config", "/nope.html"])
def test_nothing_outside_public(base, path):
    status, _, body = get(base + path)
    assert status == 404
    assert b"import" not in body


def test_security_headers(base):
    _, headers, _ = get(base + "/")
    assert "default-src 'none'" in headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_only_get_and_head(base):
    req = urllib.request.Request(base + "/", data=b"x", method="POST")
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req, timeout=5)
    assert e.value.code == 501


@pytest.fixture(scope="module")
def deploy_base(tmp_path_factory):
    secret_file = tmp_path_factory.mktemp("s") / "secret"
    secret_file.write_text("test-secret")
    port = free_port()
    env = {**os.environ, "PORT": str(port), "DEPLOY_SECRET_FILE": str(secret_file), "DEPLOY_CMD": "true"}
    proc = subprocess.Popen([sys.executable, str(ROOT / "serve.py")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            urllib.request.urlopen(url + "/", timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    yield url, b"test-secret"
    proc.terminate()
    proc.wait(timeout=5)


def post_deploy(url, ts, sig, body=b"abc123"):
    req = urllib.request.Request(url + "/_deploy", data=body, method="POST", headers={"X-Deploy-Timestamp": ts, "X-Deploy-Signature": sig})
    try:
        return urllib.request.urlopen(req, timeout=5).status
    except urllib.error.HTTPError as e:
        return e.code


def test_deploy_hook_off_without_secret(base):
    assert post_deploy(base, str(int(time.time())), "x") == 501


def test_deploy_hook_rejects_bad_signature(deploy_base):
    url, _ = deploy_base
    assert post_deploy(url, str(int(time.time())), "0" * 64) == 403


def test_deploy_hook_rejects_old_request(deploy_base):
    import hashlib
    import hmac

    url, secret = deploy_base
    ts = str(int(time.time()) - 3600)
    sig = hmac.new(secret, ts.encode() + b".abc123", hashlib.sha256).hexdigest()
    assert post_deploy(url, ts, sig) == 403


def test_deploy_hook_accepts_signed_request(deploy_base):
    import hashlib
    import hmac

    url, secret = deploy_base
    ts = str(int(time.time()))
    sig = hmac.new(secret, ts.encode() + b".abc123", hashlib.sha256).hexdigest()
    assert post_deploy(url, ts, sig) == 202
