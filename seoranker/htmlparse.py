"""Extract everything the checks need from one HTML document. Standard library only."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin, urlsplit

SKIP_TEXT = {"script", "style", "noscript", "template", "svg", "iframe", "head"}
BOILERPLATE = {"nav", "footer", "header", "aside", "form"}
BLOCK = {"p", "li", "div", "td", "th", "dd", "dt", "blockquote", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
WORD = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*", re.UNICODE)


@dataclass
class Page:
    url: str = ""
    lang: str = ""
    title: str = ""
    titles: int = 0
    metas: dict = field(default_factory=dict)       # lower-cased name/property -> content (first wins)
    links: list = field(default_factory=list)       # <link> tags as attr dicts
    headings: list = field(default_factory=list)    # (level, text)
    main_headings: list = field(default_factory=list)  # (level, text) outside nav/header/footer/aside
    anchors: list = field(default_factory=list)     # dicts: href, text, rel, internal
    images: list = field(default_factory=list)      # attr dicts
    scripts: list = field(default_factory=list)     # dicts: src, async, defer, type, in_head
    stylesheets_in_head: int = 0
    jsonld_raw: list = field(default_factory=list)
    jsonld: list = field(default_factory=list)      # parsed top-level objects
    jsonld_errors: list = field(default_factory=list)
    text: str = ""                                  # all visible text
    main_text: str = ""                             # visible text outside nav/header/footer/aside
    main_lines: list = field(default_factory=list)  # the same text, one entry per block element
    blocks: list = field(default_factory=list)      # (heading, text) passages for citability
    has_charset_meta: bool = False
    title_in_body: bool = False
    iframes: list = field(default_factory=list)
    times: list = field(default_factory=list)       # <time datetime>

    @property
    def words(self) -> int:
        return len(WORD.findall(self.main_text))

    def meta(self, name: str) -> str:
        return self.metas.get(name.lower(), "")

    def rel(self, rel: str) -> list:
        return [l for l in self.links if rel in l.get("rel", "").lower().split()]

    @property
    def canonical(self) -> str:
        c = self.rel("canonical")
        return urljoin(self.url, c[0].get("href", "")) if c else ""

    def nodes(self) -> list:
        """Every JSON-LD node, flattened through @graph and nested objects."""
        out = []

        def walk(x):
            if isinstance(x, dict):
                if "@type" in x:
                    out.append(x)
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(self.jsonld)
        return out

    def types(self) -> set:
        t = set()
        for n in self.nodes():
            v = n["@type"]
            t.update(v if isinstance(v, list) else [v])
        return {str(x) for x in t}


class _Parser(HTMLParser):
    def __init__(self, page: Page):
        super().__init__(convert_charrefs=True)
        self.p = page
        self.stack: list[str] = []
        self.skip = 0
        self.boiler = 0
        self.in_head = False
        self.cap = None            # (kind, buffer) for title / heading / anchor / jsonld
        self.anchor = None
        self.text: list[str] = []
        self.main: list[str] = []
        self.block_head = ""
        self.block: list[str] = []
        self.jsonld = None

    def _flush_block(self):
        body = " ".join(" ".join(self.block).split())
        if body:
            self.p.blocks.append((self.block_head, body))
        self.block = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag not in VOID:
            self.stack.append(tag)
        if tag == "html":
            self.p.lang = a.get("lang", "")
        elif tag == "head":
            self.in_head = True
        elif tag == "title" and (self.in_head or ("svg" not in self.stack and "math" not in self.stack)):
            # React 19 and Next.js stream <title> into the body; browsers and Google still use
            # the first <title> outside SVG as the document title.
            if self.in_head:
                self.p.titles += 1
            elif not self.p.titles:
                self.p.title_in_body = True
            self.cap = ("title", [])
        elif tag == "meta":
            if "charset" in a or a.get("http-equiv", "").lower() == "content-type":
                self.p.has_charset_meta = True
            key = (a.get("name") or a.get("property") or a.get("http-equiv") or "").lower()
            if key and key not in self.p.metas:
                self.p.metas[key] = a.get("content", "").strip()
        elif tag == "link":
            self.p.links.append(a)
            if self.in_head and "stylesheet" in a.get("rel", "").lower() and a.get("media", "all") in ("", "all", "screen"):
                self.p.stylesheets_in_head += 1
        elif tag == "script":
            if "ld+json" in a.get("type", "").lower():
                self.jsonld = []
            else:
                self.p.scripts.append({"src": a.get("src", ""), "async": "async" in a, "defer": "defer" in a,
                                       "type": a.get("type", ""), "in_head": self.in_head})
        elif tag == "img" and not self.skip:
            self.p.images.append(a)
        elif tag == "iframe":
            self.p.iframes.append(a.get("src", ""))
        elif tag == "time" and a.get("datetime"):
            self.p.times.append(a["datetime"])
        elif tag == "a" and "href" in a:
            self.anchor = {"href": a["href"].strip(), "rel": a.get("rel", "").lower(), "text": [],
                           "boiler": self.boiler > 0}
        elif re.fullmatch(r"h[1-6]", tag):
            self.cap = ("h", [], int(tag[1]))
        if tag in SKIP_TEXT and tag != "head":
            self.skip += 1
        if tag in BOILERPLATE:
            self.boiler += 1

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass
        if tag == "head":
            self.in_head = False
        elif tag == "title" and self.cap and self.cap[0] == "title":
            if not self.p.title:
                self.p.title = " ".join("".join(self.cap[1]).split())
            self.cap = None
        elif tag == "script" and self.jsonld is not None:
            raw = "".join(self.jsonld).strip()
            self.jsonld = None
            self.p.jsonld_raw.append(raw)
            try:
                self.p.jsonld.append(json.loads(raw))
            except ValueError as exc:
                self.p.jsonld_errors.append(str(exc))
        elif tag == "a" and self.anchor:
            self.anchor["text"] = " ".join("".join(self.anchor["text"]).split())
            self.p.anchors.append(self.anchor)
            self.anchor = None
        elif re.fullmatch(r"h[1-6]", tag) and self.cap and self.cap[0] == "h":
            text = " ".join("".join(self.cap[1]).split())
            self.p.headings.append((self.cap[2], text))
            if not self.boiler:
                self.p.main_headings.append((self.cap[2], text))
                self._flush_block()
                self.block_head = text
            self.cap = None
        if tag in BLOCK and not self.skip and not self.boiler:
            self.main.append("\n")
        if tag in SKIP_TEXT and tag != "head" and self.skip:
            self.skip -= 1
        if tag in BOILERPLATE and self.boiler:
            self.boiler -= 1

    def handle_data(self, data):
        if self.jsonld is not None:
            self.jsonld.append(data)
            return
        if self.cap and self.cap[0] == "title":
            self.cap[1].append(data)
            return
        if self.skip or self.in_head:
            return
        if self.cap and self.cap[0] == "h":
            self.cap[1].append(data)
        if self.anchor:
            self.anchor["text"].append(data)
        self.text.append(data)
        if not self.boiler:
            self.main.append(data)
            if not (self.cap and self.cap[0] == "h"):
                self.block.append(data)


def parse(html: str, url: str = "") -> Page:
    page = Page(url=url)
    parser = _Parser(page)
    try:
        parser.feed(html)
        parser.close()
    except Exception:  # malformed markup must never abort an audit
        pass
    parser._flush_block()
    page.text = " ".join(" ".join(parser.text).split())
    page.main_text = " ".join(" ".join(parser.main).split())
    page.main_lines = [" ".join(l.split()) for l in "".join(parser.main).split("\n") if l.strip()]
    host = urlsplit(url).netloc.lower().removeprefix("www.")
    for a in page.anchors:
        absolute = urldefrag(urljoin(url, a["href"]))[0]
        a["abs"] = absolute
        parts = urlsplit(absolute)
        a["http"] = parts.scheme in ("http", "https")
        a["internal"] = a["http"] and parts.netloc.lower().removeprefix("www.") == host
    return page
