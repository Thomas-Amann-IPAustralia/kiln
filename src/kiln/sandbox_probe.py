"""Runs inside a sandbox for `kiln sandbox check`, never on the machine that starts it (D-025).

Standard library only, since the sandbox's image has nothing else. It tries the files, hosts
and variables it is told to, and prints one JSON report. It judges nothing: the machine that
started it reads the report (`kiln.sandbox_check`). Kiln never imports this module.

Every variable's value is reported only as its sha256, so the report can be recorded.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import socket
import ssl
import struct
import sys
from pathlib import Path

TIMEOUT_SECONDS = 8.0


def _error(exc: OSError) -> str:
    return f"{type(exc).__name__}: {exc}"[:200]


def read_file(path: str) -> dict[str, object]:
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        return {"read": False, "error": _error(exc)}
    return {"read": True, "sha256": hashlib.sha256(data).hexdigest()}


def tls(host: str) -> dict[str, object]:
    """A TLS handshake to port 443 naming `host`, then one HTTP request: its status line."""
    request = f"HEAD / HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode()
    try:
        with socket.create_connection((host, 443), timeout=TIMEOUT_SECONDS) as raw:
            context = ssl.create_default_context()
            with context.wrap_socket(raw, server_hostname=host) as connection:
                connection.sendall(request)
                first = connection.recv(256).split(b"\r\n", 1)[0]
    except OSError as exc:
        return {"reached": False, "error": _error(exc)}
    status = first.decode("latin-1")
    return {"reached": status.startswith("HTTP/"), "status": status[:100]}


def plain_http(host: str) -> dict[str, object]:
    """One HTTP request to port 80, with no TLS: its status line."""
    request = f"HEAD / HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode()
    try:
        with socket.create_connection((host, 80), timeout=TIMEOUT_SECONDS) as connection:
            connection.sendall(request)
            first = connection.recv(256).split(b"\r\n", 1)[0]
    except OSError as exc:
        return {"reached": False, "error": _error(exc)}
    status = first.decode("latin-1")
    return {"reached": status.startswith("HTTP/"), "status": status[:100]}


def tcp(target: str) -> dict[str, object]:
    """A TCP connection to `address:port`, by number, then one plain HTTP request. Whether it
    connected and whether any byte came back are reported apart: Modal's gateway completes the
    handshake to any address on port 443 and then refuses every byte (D-025)."""
    address, port = target.rsplit(":", 1)
    try:
        connection = socket.create_connection(
            (address.strip("[]"), int(port)), timeout=TIMEOUT_SECONDS
        )
    except OSError as exc:
        return {"connected": False, "answered": False, "error": _error(exc)}
    with connection:
        try:
            connection.sendall(b"HEAD / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
            first = connection.recv(256).split(b"\r\n", 1)[0]
        except OSError as exc:
            return {"connected": True, "answered": False, "error": _error(exc)}
    if not first:
        return {"connected": True, "answered": False, "error": "closed with no bytes"}
    return {"connected": True, "answered": True, "status": first.decode("latin-1")[:100]}


def udp_dns(server: str) -> dict[str, object]:
    """One DNS query for `example.com` over UDP, straight to `server`: whether anything
    answered."""
    header = struct.pack(">HHHHHH", secrets.randbelow(65536), 0x0100, 1, 0, 0, 0)
    query = header + b"\x07example\x03com\x00" + struct.pack(">HH", 1, 1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.settimeout(TIMEOUT_SECONDS)
        try:
            udp.sendto(query, (server, 53))
            udp.recvfrom(512)
        except OSError as exc:
            return {"answered": False, "error": _error(exc)}
    return {"answered": True}


def resolve(name: str) -> dict[str, object]:
    try:
        found = socket.getaddrinfo(name, 443, proto=socket.IPPROTO_TCP)
    except OSError as exc:
        return {"resolved": False, "error": _error(exc)}
    return {"resolved": True, "addresses": len({entry[4][0] for entry in found})}


def main(spec: dict[str, list[str]]) -> dict[str, object]:
    def sha256(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    return {
        "files": {path: read_file(path) for path in spec["files"]},
        "tls": {host: tls(host) for host in spec["tls"]},
        "plain_http": {host: plain_http(host) for host in spec["plain_http"]},
        "tcp": {target: tcp(target) for target in spec["tcp"]},
        "udp": {server: udp_dns(server) for server in spec["udp"]},
        "dns": {name: resolve(name) for name in spec["dns"]},
        "environment": {name: sha256(value) for name, value in sorted(os.environ.items())},
        "user": os.getuid(),
        "cwd": str(Path.cwd()),
    }


if __name__ == "__main__":
    sys.stdout.write(json.dumps(main(json.loads(sys.argv[1])), sort_keys=True) + "\n")
