"""Tests for the realplay socket guard (SPEC "No network")."""

from __future__ import annotations

import shutil
import socket
import threading
from pathlib import Path

import pytest

from arc.realplay.netguard import NetworkBlocked, is_loopback, no_network

TOY_DIR = Path(__file__).resolve().parents[2] / "toy_game"
TEST_NET = ("192.0.2.1", 80)  # RFC 5737 documentation address: never routed


def test_is_loopback():
    for host in ("127.0.0.1", "127.5.6.7", "::1", "localhost", "LOCALHOST", "::ffff:127.0.0.1"):
        assert is_loopback(host), host
    for host in ("192.0.2.1", "8.8.8.8", "example.com", "::ffff:8.8.8.8", "", None, 5):
        assert not is_loopback(host), host


def test_connect_to_remote_is_blocked_and_recorded():
    with no_network() as guard:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            with pytest.raises(NetworkBlocked):
                sock.connect(TEST_NET)
            with pytest.raises(NetworkBlocked):
                sock.connect_ex(TEST_NET)
        finally:
            sock.close()
        with pytest.raises(NetworkBlocked):
            socket.create_connection(TEST_NET, timeout=1)
    assert len(guard.blocked) == 3


def test_hostname_is_blocked_without_resolving():
    with no_network() as guard:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            with pytest.raises(NetworkBlocked):
                sock.connect(("arcprize.org", 443))
        finally:
            sock.close()
    assert guard.blocked == [repr(("arcprize.org", 443))]


def test_udp_sendto_remote_is_blocked():
    with no_network() as guard:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            with pytest.raises(NetworkBlocked):
                sock.sendto(b"x", TEST_NET)
            with pytest.raises(NetworkBlocked):
                sock.sendto(b"x", 0, TEST_NET)
        finally:
            sock.close()
    assert len(guard.blocked) == 2


def test_loopback_is_allowed():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]
    accepted: list[bytes] = []

    def serve() -> None:
        conn, _ = server.accept()
        with conn:
            accepted.append(conn.recv(16))

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    try:
        with no_network() as guard, socket.create_connection(("127.0.0.1", port), 5) as client:
            client.sendall(b"ping")
        thread.join(timeout=5)
    finally:
        server.close()
    assert accepted == [b"ping"]
    assert guard.blocked == []


def test_methods_are_restored_and_nesting_works():
    before = (socket.socket.connect, socket.socket.connect_ex, socket.socket.sendto)
    with no_network() as outer:
        with no_network() as inner:
            sock = socket.socket()
            try:
                with pytest.raises(NetworkBlocked):
                    sock.connect(TEST_NET)
            finally:
                sock.close()
        sock = socket.socket()
        try:
            with pytest.raises(NetworkBlocked):
                sock.connect(TEST_NET)
        finally:
            sock.close()
    assert (socket.socket.connect, socket.socket.connect_ex, socket.socket.sendto) == before
    assert len(inner.blocked) == 1
    # The inner guard wraps the outer one, so the outer guard saw nothing while it was nested.
    assert len(outer.blocked) == 1


def test_offline_engine_makes_no_remote_connection(tmp_path):
    """The toolkit in offline mode plays the toy game with no blocked connection attempt."""
    arc_agi = pytest.importorskip("arc_agi")
    from arcengine import GameAction

    target = tmp_path / "toyg" / "v1"
    target.mkdir(parents=True)
    for name in ("metadata.json", "toyg.py"):
        shutil.copyfile(TOY_DIR / name, target / name)
    with no_network() as guard:
        arcade = arc_agi.Arcade(operation_mode=arc_agi.OperationMode.OFFLINE,
                                environments_dir=str(tmp_path),
                                recordings_dir=str(tmp_path / "rec"))
        env = arcade.make("toyg")
        assert env is not None
        env.reset()
        env.step(GameAction.ACTION1)
    assert guard.blocked == []
