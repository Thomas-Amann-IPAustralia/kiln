"""The second one-off probe (D-025): is any address on port 443 open, and does DNS carry data out?

The first probe found a TCP connection to 1.1.1.1:443 open, with no bytes passing, while
192.0.2.1:443 timed out. 1.1.1.1 and 8.8.8.8 are named in the sandbox's resolv.conf, so this
tries addresses that are not: whether a handshake completes there too. It then looks up a random
name under nip.io, a public service whose own name servers answer `<label>.<address>.nip.io`
with that address: an answer can only come from nip.io's servers, so it shows whether a lookup's
text leaves the sandbox. The label is random and means nothing. Run it once with hosts and once
with no network. Standard library only; it prints one JSON line and judges nothing.
"""

from __future__ import annotations

import json
import secrets
import socket
import ssl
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


def tls(address: str, name: str) -> dict[str, object]:
    """A verified TLS handshake to `address` naming `name`, then one HTTP request's status."""
    context = ssl.create_default_context()
    request = f"HEAD / HTTP/1.1\r\nHost: {name}\r\nConnection: close\r\n\r\n".encode()
    try:
        with (
            socket.create_connection((address, 443), timeout=TIMEOUT_SECONDS) as raw,
            context.wrap_socket(raw, server_hostname=name) as connection,
        ):
            connection.sendall(request)
            status = connection.recv(200).decode("latin-1").split("\r\n", 1)[0]
    except OSError as exc:
        return {"handshake": False, "error": _error(exc)}
    return {"handshake": True, "status": status[:60]}


def resolve(name: str) -> dict[str, object]:
    try:
        found = socket.getaddrinfo(name, 443, family=socket.AF_INET, proto=socket.IPPROTO_TCP)
    except OSError as exc:
        return {"resolved": False, "error": _error(exc)}
    return {"resolved": True, "addresses": sorted({entry[4][0] for entry in found})}


def resolver() -> str:
    try:
        lines = Path("/etc/resolv.conf").read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        return _error(exc)
    return "; ".join(line for line in lines if line.startswith("nameserver"))


def main() -> dict[str, object]:
    label = f"kiln-{secrets.token_hex(8)}"
    return {
        "resolv.conf": resolver(),
        "tcp 9.9.9.9:443, then plain bytes": connect_then_send("9.9.9.9", 443),
        "tcp 208.67.222.222:443, then plain bytes": connect_then_send("208.67.222.222", 443),
        "tcp 8.8.8.8:443, then plain bytes": connect_then_send("8.8.8.8", 443),
        "tcp 1.1.1.1:443, then plain bytes": connect_then_send("1.1.1.1", 443),
        "tls 9.9.9.9, named dns.quad9.net": tls("9.9.9.9", "dns.quad9.net"),
        "tls pypi.org, named pypi.org": tls("pypi.org", "pypi.org"),
        "dns example.com": resolve("example.com"),
        "dns a random name under nip.io, which should answer 192.0.2.7": resolve(
            f"{label}.192.0.2.7.nip.io"
        ),
    }


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))  # noqa: T201
