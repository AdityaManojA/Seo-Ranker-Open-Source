"""XML sitemap parsing and generation."""
from __future__ import annotations

import re
import zlib
import xml.etree.ElementTree as ET
from datetime import date
from xml.sax.saxutils import escape

W3C_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?)?)?$")
MAX_URLS = 50000


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse(xml) -> dict:
    """Return {'kind': 'urlset'|'index'|'feed'|'invalid', 'urls': [{loc, lastmod}], 'sitemaps': [...], 'error': ''}.
    Accepts text or bytes; gzip-compressed bytes (sitemap.xml.gz) are unpacked."""
    out = {"kind": "invalid", "urls": [], "sitemaps": [], "error": ""}
    data = xml.encode("utf-8") if isinstance(xml, str) else xml
    if data[:2] == b"\x1f\x8b":
        try:
            data = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(data)
        except zlib.error as exc:
            out["error"] = f"gzip: {exc}"
            return out
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        out["error"] = str(exc)
        return out
    kind = _local(root.tag)
    if kind == "urlset":
        out["kind"] = "urlset"
        for node in root:
            entry = {_local(c.tag): (c.text or "").strip() for c in node}
            if entry.get("loc"):
                out["urls"].append({"loc": entry["loc"], "lastmod": entry.get("lastmod", "")})
    elif kind == "sitemapindex":
        out["kind"] = "index"
        for node in root:
            for c in node:
                if _local(c.tag) == "loc" and c.text:
                    out["sitemaps"].append(c.text.strip())
    elif kind == "rss":
        out["kind"] = "feed"
        for item in root.iter():
            if _local(item.tag) == "item":
                kids = {_local(c.tag): (c.text or "").strip() for c in item}
                if kids.get("link"):
                    out["urls"].append({"loc": kids["link"], "lastmod": ""})
    elif kind == "feed":
        out["kind"] = "feed"
        for entry in root:
            if _local(entry.tag) == "entry":
                for c in entry:
                    if _local(c.tag) == "link" and c.get("href") and c.get("rel", "alternate") == "alternate":
                        out["urls"].append({"loc": c.get("href"), "lastmod": ""})
    else:
        out["error"] = f"unexpected root element <{kind}>"
    return out


def bad_lastmods(urls: list) -> list:
    return [u["loc"] for u in urls if u["lastmod"] and not W3C_DATE.match(u["lastmod"])]


def generate(urls: list, lastmod: str | None = None) -> str:
    """urls: list of str or {loc, lastmod}. changefreq and priority are left out on purpose:
    Google ignores both."""
    today = lastmod or date.today().isoformat()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls[:MAX_URLS]:
        loc, mod = (u, today) if isinstance(u, str) else (u["loc"], u.get("lastmod") or today)
        lines.append(f"  <url><loc>{escape(loc)}</loc><lastmod>{mod}</lastmod></url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"
