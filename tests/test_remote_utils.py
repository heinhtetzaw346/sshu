import pytest

from sshu.conn import remote_utils


def test_scan_never_authenticates(monkeypatch):
    # regression: scan used to build SSHClient and auth with password="",
    # which tried every key in the agent and ~/.ssh and burned MaxAuthTries

    class ExplodingClient:
        def __init__(self, *a, **kw):
            raise AssertionError("host key scan must not build an SSHClient")

        def connect(self, *a, **kw):
            raise AssertionError("host key scan must not authenticate")

    monkeypatch.setattr(remote_utils.paramiko, "SSHClient", ExplodingClient)

    # connection will fail here, what matters is that it does not fall back to auth
    with pytest.raises(Exception):
        remote_utils.get_host_key("127.0.0.1", "1")


def test_get_host_key_without_auth(monkeypatch):
    sentinel = object()

    class FakeTransport:
        banner_timeout = None

        def __init__(self, sock):
            self.closed = False

        def start_client(self, timeout=None):
            return None

        def get_remote_server_key(self):
            return sentinel

        def close(self):
            self.closed = True

    class FakeSocket:
        def settimeout(self, t):
            pass

        def connect(self, addr):
            pass

        def close(self):
            pass

    monkeypatch.setattr(remote_utils.paramiko, "Transport", FakeTransport)
    monkeypatch.setattr(
        remote_utils.socket,
        "getaddrinfo",
        lambda *a, **kw: [(2, 1, 6, "", ("127.0.0.1", 22))],
    )
    monkeypatch.setattr(remote_utils.socket, "socket", lambda *a, **kw: FakeSocket())

    assert remote_utils.get_host_key("127.0.0.1", "22") is sentinel
