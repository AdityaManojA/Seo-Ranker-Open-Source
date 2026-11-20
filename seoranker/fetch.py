"""HTTP fetching with a recorded redirect chain. Standard library only."""
from __future__ import annotations

import gzip
import ipaddress
import socket
import ssl
import time
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

from . import USER_AGENT

MAX_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 10


@dataclass
class Response:
    url: str
    final_url: str = ""
    status: int = 0
    headers: dict = field(default_factory=dict)
    text: str = ""
    size: int = 0
    elapsed_ms: int = 0
    chain: list = field(default_factory=list)  # [(status, url), ...] before the final response
    error: str = ""
    declared_charset: str = ""
    decode_errors: int = 0

    @property
    def ok(self) -> bool:
        return not self.error and 200 <= self.status < 300

    def header(self, name: str) -> str:
        return self.headers.get(name.lower(), "")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401 - stop urllib following redirects
        return None


def _is_public_host(host: str) -> bool:
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return True  # let the request itself report the DNS error
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False
    return True


def _charset(content_type: str) -> str:
    for part in content_type.split(";"):
        part = part.strip()
        if part.lower().startswith("charset="):
            return part.split("=", 1)[1].strip("\"' ")
    return ""


def _decode(raw: bytes, content_type: str) -> tuple[str, str, int]:
    declared = _charset(content_type)
    if not declared:
        head = raw[:2048].lower()
        idx = head.find(b"charset=")
        if idx != -1:
            tail = head[idx + 8: idx + 40].lstrip(b"\"' ")
            declared = bytes(c for c in tail.split(b">")[0] if chr(c).isalnum() or c in b"-_").decode("ascii")
    for enc in (declared, "utf-8"):
        if not enc:
            continue
        try:
            text = raw.decode(enc, errors="replace")
            return text, declared, text.count("�")
        except LookupError:
            continue
    text = raw.decode("latin-1")
    return text, declared, 0


def fetch(url: str, *, method: str = "GET", timeout: float = 20, allow_private: bool = False,
          user_agent: str = USER_AGENT, headers: dict | None = None, max_bytes: int = MAX_BYTES) -> Response:
    """Fetch a URL, following redirects by hand so every hop is recorded."""
    res = Response(url=url)
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    current = url
    started = time.monotonic()
    for _ in range(MAX_REDIRECTS + 1):
        parts = urlsplit(current)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            res.error = f"unsupported URL: {current}"
            break
        if not allow_private and not _is_public_host(parts.hostname):
            res.error = f"refused private or loopback host {parts.hostname} (pass --allow-private for local sites)"
            break
        req = urllib.request.Request(current, method=method, headers={
            "User-Agent": user_agent, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate", **(headers or {})})
        try:
            resp = opener.open(req, timeout=timeout)
        except urllib.error.HTTPError as exc:
            resp = exc
        except (urllib.error.URLError, OSError, ValueError) as exc:
            res.error = f"{type(exc).__name__}: {getattr(exc, 'reason', exc)}"
            break
        status = resp.status if hasattr(resp, "status") else resp.code
        hdrs = {k.lower(): v for k, v in resp.headers.items()}
        if status in (301, 302, 303, 307, 308) and hdrs.get("location"):
            res.chain.append((status, current))
            current = urljoin(current, hdrs["location"])
            resp.close()
            continue
        raw = b"" if method == "HEAD" else resp.read(max_bytes + 1)
        resp.close()
        enc = hdrs.get("content-encoding", "").lower()
        try:
            if enc == "gzip":
                raw = gzip.decompress(raw)
            elif enc == "deflate":
                raw = zlib.decompress(raw)
        except (OSError, zlib.error):
            pass
        res.status, res.headers, res.final_url, res.size = status, hdrs, current, len(raw)
        res.text, res.declared_charset, res.decode_errors = _decode(raw[:max_bytes], hdrs.get("content-type", ""))
        break
    else:
        res.error = f"more than {MAX_REDIRECTS} redirects"
    res.final_url = res.final_url or current
    res.elapsed_ms = int((time.monotonic() - started) * 1000)
    return res


def origin(url: str) -> str:
    p = urlsplit(url)
    return f"{p.scheme}://{p.netloc}"
