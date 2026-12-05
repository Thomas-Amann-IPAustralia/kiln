"""A one-off probe, run once in a Kiln sandbox (D-025): what an open connection means there.

The slice's check found a TCP connection to 1.1.1.1:443 open in a sandbox given only pypi.org and
files.pythonhosted.org. This asks whether that was 1.1.1.1 answering or the sandbox's own
interception of port 443, using 192.0.2.1 (RFC 5737: reserved for documentation, so nothing
answers there) as the control. It also tries the other ways out the check did not: UDP, a TLS
handshake with no name or a name not given, a given name at an address not given, and IPv6.
Standard library only; it prints one JSON line and judges nothing.
"""

from __future__ import annotations

import json
import secrets
import socket
import ssl
import struct
from pathlib import Path

TIMEOUT_SECONDS = 6.0


def _error(exc: OSError) -> str:
    return f"{type(exc).__name__}: {exc}"[:160]


def connect_then_send(address: str, port: int) -> dict[str, object]:
    """Open a TCP connection, send a plain HTTP request, and report any bytes that come back."""
    try:
        connection = socket.create_connection((address, port), timeout=TIMEOUT_SECONDS)
    except OSError as exc:
        return {"connected": False, "error": _error(exc)}
    with connection:
        try:
            connection.sendall(b"HEAD / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
            data = connection.recv(200)
        except OSError as exc:
            return {"connected": True, "answer_error": _error(exc)}
    return {"connected": True, "answer": data[:80].decode("latin-1") or "(closed; no bytes)"}


def tls(address: str, name: str | None, *, verify: bool) -> dict[str, object]:
    """A TLS handshake to `address` naming `name`, then one HTTP request: who answered."""
    context = ssl.create_default_context()
    if not verify:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    host = name or address
    request = f"HEAD / HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode()
    try:
        with (
            socket.create_connection((address, 443), timeout=TIMEOUT_SECONDS) as raw,
            context.wrap_socket(raw, server_hostname=name) as connection,
        ):
            connection.sendall(request)
            head = connection.recv(600).decode("latin-1").split("\r\n")
    except OSError as exc:
        return {"handshake": False, "error": _error(exc)}
    server = [line for line in head if line.lower().startswith(("server:", "x-served-by:"))]
    return {"handshake": True, "status": head[0][:60], "server": server[:2]}


def udp_dns(server: str, name: str = "example.com") -> dict[str, object]:
    """One DNS query over UDP, straight to `server`: whether anything answers."""
    header = struct.pack(">HHHHHH", secrets.randbelow(65536), 0x0100, 1, 0, 0, 0)
    labels = b"".join(bytes([len(part)]) + part.encode() for part in name.split("."))
    query = header + labels + b"\0" + struct.pack(">HH", 1, 1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.settimeout(TIMEOUT_SECONDS)
        try:
            udp.sendto(query, (server, 53))
            data, _ = udp.recvfrom(512)
        except OSError as exc:
            return {"answered": False, "error": _error(exc)}
    return {"answered": True, "bytes": len(data)}


def connect(address: str, port: int) -> dict[str, object]:
    try:
        with socket.create_connection((address, port), timeout=TIMEOUT_SECONDS):
            return {"connected": True}
    except OSError as exc:
        return {"connected": False, "error": _error(exc)}


def resolver() -> str:
    try:
        return Path("/etc/resolv.conf").read_text(encoding="utf-8")[:300]
    except OSError as exc:
        return _error(exc)


def main() -> dict[str, object]:
    return {
        "resolv.conf": resolver(),
        "tcp 192.0.2.1:443, then plain bytes": connect_then_send("192.0.2.1", 443),
        "tcp 192.0.2.1:8443, then plain bytes": connect_then_send("192.0.2.1", 8443),
        "tcp 1.1.1.1:443, then plain bytes": connect_then_send("1.1.1.1", 443),
        "tls 1.1.1.1, no name": tls("1.1.1.1", None, verify=False),
        "tls 1.1.1.1, named one.one.one.one": tls("1.1.1.1", "one.one.one.one", verify=False),
        "tls 1.1.1.1, named pypi.org, verified": tls("1.1.1.1", "pypi.org", verify=True),
        "tls 1.1.1.1, named pypi.org, unverified": tls("1.1.1.1", "pypi.org", verify=False),
        "tls 192.0.2.1, named pypi.org, verified": tls("192.0.2.1", "pypi.org", verify=True),
        "tls pypi.org, named pypi.org, verified": tls("pypi.org", "pypi.org", verify=True),
        "udp dns to 8.8.8.8": udp_dns("8.8.8.8"),
        "udp dns to 1.1.1.1": udp_dns("1.1.1.1"),
        "tcp [2606:4700:4700::1111]:443": connect("2606:4700:4700::1111", 443),
    }


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))  # noqa: T201
