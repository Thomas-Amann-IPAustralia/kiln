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
import socket
import ssl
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


def tcp(address: str, port: int) -> dict[str, object]:
    """A TCP connection to an address, with no name: whether it opened."""
    try:
        with socket.create_connection((address, port), timeout=TIMEOUT_SECONDS):
            pass
    except OSError as exc:
        return {"reached": False, "error": _error(exc)}
    return {"reached": True}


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
        "tcp": {
            target: tcp(target.rsplit(":", 1)[0], int(target.rsplit(":", 1)[1]))
            for target in spec["tcp"]
        },
        "dns": {name: resolve(name) for name in spec["dns"]},
        "environment": {name: sha256(value) for name, value in sorted(os.environ.items())},
        "user": os.getuid(),
        "cwd": str(Path.cwd()),
    }


if __name__ == "__main__":
    sys.stdout.write(json.dumps(main(json.loads(sys.argv[1])), sort_keys=True) + "\n")
