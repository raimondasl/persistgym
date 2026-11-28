"""A socket guard for the real-play verifier: no connection leaves the machine (SPEC "No network").

``no_network()`` is a context manager that, while active, makes every socket connection to a
non-loopback address raise ``NetworkBlocked``. It is modelled on ``guard_network`` in
``arc/offline_smoke_inner.py``, which patches ``socket.socket.connect`` and ``connect_ex``. This
guard patches the same two methods, plus ``sendto`` (a UDP datagram, such as a DNS query, needs
no ``connect``), and restores all three on exit, so tests can use it and nest it.

Loopback means an address that ``ipaddress`` calls loopback (127.0.0.0/8, ::1, and IPv4-mapped
forms of them) or the name ``localhost``. A hostname other than ``localhost`` is blocked without
being resolved, since resolving it would itself use the network. An address that is not a
(host, port, ...) tuple is allowed only for AF_UNIX sockets, which are local by construction.

Every blocked attempt is recorded on the guard (``blocked``), so a test can show that a block of
code tried nothing: ``with no_network() as guard: ...; assert guard.blocked == []``. A blocked
attempt raises inside the guarded code, which may catch it, so ``blocked`` is the record to check.

The patch is process-wide (class attributes of ``socket.socket``) and is not meant for use from
several threads at once with different guards.
"""

from __future__ import annotations

import ipaddress
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

LOOPBACK_NAMES = frozenset({"localhost"})


class NetworkBlocked(RuntimeError):
    """Raised for a socket connection to a non-loopback address while the guard is active."""


def is_loopback(host: Any) -> bool:
    if not isinstance(host, str):
        return False
    if host.lower() in LOOPBACK_NAMES:
        return True
    try:
        addr = ipaddress.ip_address(host.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return addr.is_loopback


@dataclass
class Guard:
    blocked: list[str] = field(default_factory=list)

    def check(self, sock: socket.socket, address: Any) -> None:
        if isinstance(address, tuple) and address:
            if is_loopback(address[0]):
                return
        elif getattr(socket, "AF_UNIX", None) is not None and sock.family == socket.AF_UNIX:
            return
        self.blocked.append(repr(address))
        raise NetworkBlocked(f"realplay network guard blocked a connection to {address!r}")


@contextmanager
def no_network() -> Iterator[Guard]:
    """Block every non-loopback socket connection inside the ``with`` block."""
    guard = Guard()
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_sendto = socket.socket.sendto

    def connect(sock: socket.socket, address: Any) -> None:
        guard.check(sock, address)
        real_connect(sock, address)

    def connect_ex(sock: socket.socket, address: Any) -> int:
        guard.check(sock, address)
        return real_connect_ex(sock, address)

    def sendto(sock: socket.socket, data: Any, *args: Any) -> int:
        if args:
            guard.check(sock, args[-1])
        return real_sendto(sock, data, *args)

    socket.socket.connect = connect  # type: ignore[method-assign]
    socket.socket.connect_ex = connect_ex  # type: ignore[method-assign]
    socket.socket.sendto = sendto  # type: ignore[method-assign, assignment]
    try:
        yield guard
    finally:
        socket.socket.connect = real_connect  # type: ignore[method-assign]
        socket.socket.connect_ex = real_connect_ex  # type: ignore[method-assign]
        socket.socket.sendto = real_sendto  # type: ignore[method-assign]
