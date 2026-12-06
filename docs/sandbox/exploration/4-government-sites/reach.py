"""A one-off reachability probe (D-020, D-027): do the six government sites answer from Modal?

Six golden keys (D-015) rest on pages at these hosts, which refuse Claude Code's cloud
environment upstream. The Researcher will run on Modal, so this asks each host for its home page
from a Modal sandbox. It sends one plain request per page with Python's own client and its
default identity, follows a redirect only within the same host, and works around nothing: a
refusal is recorded as a refusal (D-020). It keeps no page: it prints the status, a few headers,
the page's title and the hash of the bytes read. Standard library only; it prints one JSON line
and judges nothing.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from email.message import Message

HOSTS = (
    "www.cyber.gov.au",
    "www.digital.gov.au",
    "www.finance.gov.au",
    "www.industry.gov.au",
    "www.naa.gov.au",
    "www.protectivesecurity.gov.au",
)
TIMEOUT_SECONDS = 20.0
MAX_HOPS = 3
MAX_BYTES = 400_000
HEADERS = ("content-type", "location", "server")
_TITLE = re.compile(rb"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Report a redirect instead of following it, so a hop to another host is never made."""

    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def _headers(headers: Message) -> dict[str, str]:
    return {name: headers[name] for name in HEADERS if headers[name] is not None}


class Hop(dict[str, object]):
    """One request's report, as printed."""

    def redirect(self) -> str | None:
        """Where a 3xx answer points, if it does."""
        status, headers = self.get("status"), self.get("headers")
        if not (isinstance(status, int) and 300 <= status < 400 and isinstance(headers, dict)):
            return None
        location = headers.get("location")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        return location if isinstance(location, str) else None


def _hop(url: str) -> Hop:
    """One request: its status, chosen headers, and the title and hash of the bytes read."""
    try:
        with _OPENER.open(url, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(MAX_BYTES)
            status, headers = response.status, response.headers
    except urllib.error.HTTPError as exc:
        body = exc.read(MAX_BYTES)
        status, headers = exc.code, exc.headers
    except (OSError, ValueError) as exc:
        return Hop(url=url, error=f"{type(exc).__name__}: {exc}"[:200])
    title = _TITLE.search(body)
    return Hop(
        url=url,
        status=status,
        headers=_headers(headers),
        bytes_read=len(body),
        sha256=hashlib.sha256(body).hexdigest(),
        title=" ".join(title.group(1).decode("utf-8", "replace").split())[:120] if title else None,
    )


def reach(host: str) -> list[Hop]:
    """The home page, following redirects within the same host only."""
    url = f"https://{host}/"
    hops: list[Hop] = []
    for _ in range(MAX_HOPS):
        hop = _hop(url)
        hops.append(hop)
        location = hop.redirect()
        if location is None:
            break
        following = urllib.parse.urljoin(url, location)
        if urllib.parse.urlsplit(following).hostname != host:
            break
        url = following
    return hops


def main() -> None:
    with ThreadPoolExecutor(max_workers=len(HOSTS)) as pool:
        results = dict(zip(HOSTS, pool.map(reach, HOSTS), strict=True))
    sys.stdout.write(json.dumps(results, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
