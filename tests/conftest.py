"""Shared fixtures for the CloudB4Code Next test suite.

- Bootstraps ``sys.path`` so ``import lunchrush`` works from the repo root.
- ``fresh_state``: an empty, per-test state directory (``tmp_path /
  "lunchrush_state"``). Tests must never touch the repo's real
  ``lunchrush_state/`` scratch directory or any live user state.
- ``web_client``: a real HTTP server on an ephemeral 127.0.0.1 port,
  bound to a fresh state dir, plus a tiny urllib client. The server is
  shut down in teardown. No other ports, no network beyond loopback.
"""

import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunchrush.web import make_handler  # noqa: E402


@pytest.fixture
def fresh_state(tmp_path):
    """An empty state directory path (created on demand by State)."""
    return tmp_path / "lunchrush_state"


class WebClient:
    """Minimal urllib client for the ephemeral test server."""

    def __init__(self, port):
        self.base = f"http://127.0.0.1:{port}"

    def request(self, method, path, data=None):
        url = self.base + path
        body = urllib.parse.urlencode(data).encode() if data is not None else None
        req = urllib.request.Request(url, data=body, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, data):
        return self.request("POST", path, data)


@pytest.fixture
def web_client(fresh_state):
    """(state_dir, client) with a live server on an ephemeral port."""
    handler = make_handler(str(fresh_state))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield fresh_state, WebClient(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
