"""Every audit check, in one registry.

A check returns (status, evidence). status is one of:
  pass | warn | fail | na
`na` means "could not be measured here" and is left out of the score entirely, so a
missing API key or an inapplicable check never drags a site down.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit

from . import citability, schema
from .htmlparse import WORD, Page

# id: (category, weight, scope, title, fix)
REGISTRY = {
    # ------------------------------------------------------------ technical
    "https": ("technical", 10, "site", "Site is served over HTTPS and HTTP redirects to it",
              "Serve every URL over HTTPS and 301 the http:// version to it."),
    "host_consolidation": ("technical", 6, "site", "www and non-www resolve to one host",
                           "301 one hostname to the other, and make sure the certificate covers both."),
    "robots_txt": ("technical", 6, "site", "robots.txt exists and does not block the site",
                   "Publish /robots.txt with 'User-agent: *' / 'Allow: /' and a Sitemap line."),
    "sitemap": ("technical", 6, "site", "XML sitemap is present, valid and matches the live host",
                "Generate a sitemap of canonical, indexable URLs on the live hostname and reference it in robots.txt."),
    "mirror_hosts": ("technical", 4, "site", "Mirror hostnames redirect or canonicalise to the main site",
                     "301 the mirror to the main host, or serve rel=canonical pointing at the main host on every page."),
    "soft_404": ("technical", 6, "site", "Unknown URLs return a real 404",
                 "Return HTTP 404 for missing pages. For single-page apps, drop the catch-all rewrite to index.html."),
    "security_headers": ("technical", 4, "site", "Security headers are set",
                         "Send Strict-Transport-Security, X-Content-Type-Options, Content-Security-Policy and Referrer-Policy."),
    "status_ok": ("technical", 10, "page", "Page returns HTTP 200", "Fix or redirect URLs that do not return 200."),
    "indexable": ("technical", 10, "page", "Page is not blocked from indexing",
                  "Remove noindex from pages that should rank. Keep it on admin, thank-you and policy pages."),
    "canonical": ("technical", 8, "page", "Canonical URL is present and points at the live URL",
                  "Add <link rel=\"canonical\"> with the absolute, final URL of the page."),
    "charset": ("technical", 4, "page", "Character encoding is declared and the text decodes cleanly",
                "Save files as UTF-8 and declare <meta charset=\"utf-8\"> first in <head>. Re-save any file showing �."),
    "viewport": ("technical", 5, "page", "Mobile viewport is set",
                 "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">."),
    "lang": ("technical", 3, "page", "<html lang> is set", "Set the page language, for example <html lang=\"en-IN\">."),
    "ssr_content": ("technical", 8, "page", "Main content is in the initial HTML, without JavaScript",
                    "Server-render or pre-render the page. Most AI crawlers do not run JavaScript."),
    "render_parity": ("technical", 6, "page", "Raw HTML and the rendered page carry the same content",
                      "Server-render or pre-render the content visitors see, and keep pre-rendered text identical to it."),
    "redirect_chain": ("technical", 3, "page", "URL resolves in at most one redirect",
                       "Link to and redirect straight to the final URL."),
    "mixed_content": ("technical", 3, "page", "No http:// resources on an https:// page", "Load every resource over HTTPS."),
    "url_hygiene": ("technical", 2, "page", "URL is short, lowercase and hyphenated",
                    "Use lowercase, hyphen-separated paths under ~100 characters. Redirect old URLs when you change them."),
    # ------------------------------------------------------------ on-page
    "title": ("onpage", 10, "page", "Title tag is present and 15-60 characters",
              "Write one unique title per page: primary topic first, brand last, 15-60 characters."),
    "meta_description": ("onpage", 7, "page", "Meta description is present and 70-160 characters",
                         "Write a 70-160 character description that states what the page offers."),
    "h1": ("onpage", 8, "page", "Exactly one H1", "Use a single H1 that names the page topic."),
    "heading_order": ("onpage", 4, "page", "Heading levels are not skipped", "Nest headings in order: H1, then H2, then H3."),
    "unique_titles": ("onpage", 6, "cross", "Titles are unique across pages", "Give every page its own title."),
    "unique_descriptions": ("onpage", 4, "cross", "Meta descriptions are unique across pages",
                            "Give every page its own description."),
    # ------------------------------------------------------------ content
    "word_count": ("content", 8, "page", "Page has enough original text to rank (300+ words)",
                   "Add substance a visitor needs: specifics, prices, process, answers. Do not pad."),
    "readability": ("content", 3, "page", "Text is readable (Flesch reading ease 50+)",
                    "Shorten sentences and prefer common words."),
    "author_date": ("content", 5, "page", "Articles show an author and a date",
                    "Add a visible byline and publish/update date, and mirror both in Article schema."),
    "claims": ("content", 3, "page", "Titles, headings and schema avoid unprovable superlatives",
               "Replace 'best', '#1', 'premier' and similar with a fact that shows it: years, clients, results, prices."),
    "trust_pages": ("content", 5, "site", "About, contact and privacy pages are linked from the home page",
                    "Link About, Contact and Privacy Policy from the header or footer."),
    "duplicate_content": ("content", 6, "cross", "Pages are not near-duplicates of each other",
                          "Rewrite, merge or canonicalise pages that share most of their text."),
    # ------------------------------------------------------------ schema
    "jsonld_present": ("schema", 8, "page", "Valid JSON-LD structured data is present",
                       "Add JSON-LD describing the page and the organisation behind it."),
    "schema_required": ("schema", 8, "page", "Structured data has its required properties",
                        "Fill in the properties listed in the evidence."),
    "schema_ids": ("schema", 4, "page", "Every referenced @id is defined on the same page",
                   "Repeat the referenced node (for example the organisation) on each page that points at it."),
    "schema_placeholders": ("schema", 4, "page", "Structured data holds real values, not template text",
                            "Replace placeholder values with real ones."),
    "schema_ratings": ("schema", 3, "page", "No self-serving review markup on the business's own entity",
                       "Remove aggregateRating/review from your own LocalBusiness or Organization node: Google ignores it."),
    "entity_node": ("schema", 6, "site", "Home page defines the organisation with logo and sameAs profiles",
                    "Add an Organization or LocalBusiness node with name, url, logo and sameAs links to your real profiles."),
    "breadcrumbs": ("schema", 3, "page", "Inner pages carry BreadcrumbList markup", "Add BreadcrumbList to every page below the home page."),
    # ------------------------------------------------------------ geo (AI search)
    "ai_search_bots": ("geo", 10, "site", "AI search and assistant crawlers may fetch the site",
                       "Allow the bots listed in the evidence in robots.txt, or you cannot appear in their answers."),
    "llms_txt": ("geo", 2, "site", "llms.txt is present and well-formed",
                 "Publish /llms.txt: an H1, a one-line summary, then lists of '- [Page](url): description'."),
    "citability": ("geo", 10, "page", "Page has passages an answer engine can quote",
                   "Open sections with a direct, self-contained answer of 40-200 words that includes a concrete fact."),
    "answer_structure": ("geo", 5, "page", "Content is organised around the questions people ask",
                         "Use question-style headings or an FAQ block, with the answer straight after."),
    "snippet_controls": ("geo", 4, "page", "Snippets and previews are not restricted",
                         "Remove nosnippet and max-snippet:0 unless you mean to keep the page out of AI answers."),
    # ------------------------------------------------------------ performance
    "core_web_vitals": ("performance", 15, "site", "Core Web Vitals pass for real users (field data)",
                        "Fix the failing metric named in the evidence."),
    "lab_performance": ("performance", 8, "site", "Lighthouse mobile performance score is 90+",
                        "Work through the Lighthouse opportunities, largest first."),
    "response_time": ("performance", 3, "page", "HTML arrives quickly", "Cache HTML at the edge and cut server work."),
    "html_size": ("performance", 3, "page", "HTML document is under 200 KB", "Move inline data, SVG and CSS out of the document."),
    "render_blocking": ("performance", 6, "page", "Few render-blocking scripts and stylesheets in <head>",
                        "Add defer or async to scripts, inline critical CSS, and load the rest late."),
    "compression": ("performance", 4, "page", "HTML is compressed", "Enable gzip or brotli on the server or CDN."),
    "third_party": ("performance", 2, "page", "Third-party script hosts are kept low", "Remove tags you do not use and load the rest through one tag manager."),
    # ------------------------------------------------------------ images
    "image_alt": ("images", 6, "page", "Images have alt attributes", "Describe each meaningful image; use alt=\"\" for decoration."),
    "image_dimensions": ("images", 4, "page", "Images declare width and height", "Set width and height so the layout does not shift."),
    "image_lazy": ("images", 2, "page", "Below-the-fold images are lazy-loaded", "Add loading=\"lazy\" to images below the first screen."),
    "image_formats": ("images", 3, "page", "Images use modern formats", "Serve WebP or AVIF with srcset sizes."),
    # ------------------------------------------------------------ links
    "internal_links": ("links", 5, "page", "Page links to at least three other internal pages", "Link to related pages with descriptive anchor text."),
    "anchor_text": ("links", 3, "page", "Anchor text is descriptive", "Replace 'click here' and 'read more' with words that name the target."),
    "broken_links": ("links", 10, "cross", "Internal links resolve", "Fix or remove the links listed in the evidence."),
    "orphan_pages": ("links", 4, "cross", "Every sitemap URL is linked from another page", "Link orphan pages from a relevant hub or remove them from the sitemap."),
    # ------------------------------------------------------------ social
    "open_graph": ("social", 6, "page", "Open Graph tags are complete", "Add og:title, og:description, og:image (1200x630) and og:url."),
    "twitter_card": ("social", 2, "page", "Twitter/X card is set", "Add <meta name=\"twitter:card\" content=\"summary_large_image\">."),
    # ------------------------------------------------------------ international
    "hreflang": ("international", 6, "page", "hreflang annotations are valid",
                 "Use valid language-region codes, absolute URLs, a self-reference and x-default."),
    "hreflang_reciprocal": ("international", 4, "cross", "hreflang links are reciprocal", "Every alternate must link back."),
    # ------------------------------------------------------------ local
    "local_schema": ("local", 10, "site", "LocalBusiness schema has address, phone, coordinates and hours",
                     "Complete the LocalBusiness node; it must match your Google Business Profile exactly."),
    "nap_visible": ("local", 8, "site", "Name, address and phone are visible in the page text and match the schema",
                    "Show the same name, address and phone in the footer as in the schema and on every listing."),
    "tel_link": ("local", 3, "site", "Phone number is a tap-to-call link", "Wrap the number in <a href=\"tel:+...\">."),
    "map_link": ("local", 3, "site", "Page links to or embeds the business on a map", "Link the exact map listing (hasMap) or embed it."),
    "geo_precision": ("local", 2, "site", "Coordinates are precise to at least four decimal places",
                      "Copy the coordinates from the pin of your own listing, not the building or mall."),
}

CATEGORY_WEIGHTS = {"technical": 20, "onpage": 14, "content": 13, "geo": 13, "schema": 10, "performance": 10,
                    "local": 10, "links": 7, "images": 5, "social": 3, "international": 2}
CATEGORY_NAMES = {"technical": "Technical", "onpage": "On-page", "content": "Content", "geo": "AI search (GEO)",
                  "schema": "Structured data", "performance": "Performance", "local": "Local SEO", "links": "Links",
                  "images": "Images", "social": "Social previews", "international": "International"}

SUPERLATIVE = re.compile(
    r"(?<![\w-])(best|#\s?1|no\.?\s?1|number\s+one|top[- ]rated|premier|leading|cheapest|lowest[- ]price|unbeatable|"
    r"world[- ]class|guaranteed|award[- ]winning|most trusted|elite)(?![\w-])", re.I)
# Phrases where the word is not a claim about the business.
SUPERLATIVE_OK = re.compile(r"best (practices?|before|wishes|regards|of luck|way|ways|to|for you|suited|of the|known)|best[- ]selling author|"
                            r"at best\b|premier league|leading to\b|(is|are|was) guaranteed", re.I)


def claims(page: Page) -> list:
    """Unprovable superlatives in the places search engines and assistants weigh most."""
    org = next((n for n in page.nodes() if schema.is_local(n) or "Organization" in schema.type_list(n)), {})
    places = [("title", page.title), ("meta description", page.meta("description")),
              ("H1", next((h for lvl, h in page.headings if lvl == 1), "")), ("schema name", str(org.get("name", "")))]
    found = []
    for where, text in places:
        cleaned = SUPERLATIVE_OK.sub("", text or "")
        words = sorted({m.group(0).lower() for m in SUPERLATIVE.finditer(cleaned)})
        if words:
            found.append(f"{where}: {', '.join(words)}")
    return found


APP_SHELL = re.compile(r'<div[^>]+id="(root|app|__next|__nuxt|svelte|q-app)"', re.I)


GENERIC_ANCHORS = {"click here", "here", "read more", "learn more", "more", "this", "link", "details", "view more"}
# BCP 47 is case-insensitive, so en-gb and en-GB are the same code.
HREFLANG = re.compile(r"^(x-default|[a-z]{2,3}(-[a-z]{4})?(-([a-z]{2}|\d{3}))?)$", re.I)
QUESTION = citability.QUESTION


def digits(s: str) -> str:
    return re.sub(r"\D", "", s or "")


def syllables(word: str) -> int:
    word = word.lower()
    groups = re.findall(r"[aeiouy]+", word)
    n = len(groups)
    if word.endswith("e") and n > 1 and not word.endswith(("le", "ee")):
        n -= 1
    return max(1, n)


def sentence_length(lines: list) -> float:
    """Mean words per sentence over prose blocks."""
    prose = [l for l in lines if len(WORD.findall(l)) >= 6]
    sentences = sum(max(1, len(re.findall(r"[.!?]+(?:\s|$)", l))) for l in prose)
    return len(WORD.findall(" ".join(prose))) / sentences if sentences else 0.0


def flesch(lines: list) -> float | None:
    """Flesch reading ease over prose only: headings, buttons and list stubs (blocks
    under six words) are not sentences and would skew the average."""
    prose = [l for l in lines if len(WORD.findall(l)) >= 6]
    text = " ".join(prose)
    words = WORD.findall(text)
    sentences = sum(max(1, len(re.findall(r"[.!?]+(?:\s|$)", l))) for l in prose)
    if len(words) < 100 or not sentences:
        return None
    return 206.835 - 1.015 * (len(words) / sentences) - 84.6 * (sum(syllables(w) for w in words) / len(words))


def is_article(page: Page) -> bool:
    return bool(page.types() & {"Article", "BlogPosting", "NewsArticle"}) or bool(
        re.search(r"/(blog|news|articles?|posts?)/[^/]+", urlsplit(page.url).path))


def local_node(page: Page, strict: bool = True) -> dict | None:
    """The LocalBusiness node of a business with a physical presence. With strict=True a
    node that names no street, phone or coordinates is ignored: that is a national or
    online business using a LocalBusiness subtype, and local checks would misjudge it."""
    for n in page.nodes():
        if schema.is_local(n):
            addr = n.get("address") if isinstance(n.get("address"), dict) else {}
            if not strict or addr.get("streetAddress") or n.get("geo") or n.get("telephone"):
                return n
    return None


def page_checks(res, page: Page, is_home: bool) -> dict:
    """Run every page-scope check. Returns {check_id: (status, evidence)}."""
    out = {}
    url = res.final_url
    https = url.startswith("https://")

    if res.status == 429:
        out["status_ok"] = ("na", "rate-limited (HTTP 429): the server asked the crawler to slow down; re-run with a larger --delay")
        return out
    out["status_ok"] = ("pass", "") if res.status == 200 else ("fail", f"HTTP {res.status or res.error}")
    if res.status != 200:
        return out

    robots_meta = (page.meta("robots") + "," + page.meta("googlebot") + "," + res.header("x-robots-tag")).lower()
    if "noindex" in robots_meta:
        out["indexable"] = ("fail" if is_home else "warn", "noindex is set" + ("" if is_home else " (fine if intended)"))
    else:
        out["indexable"] = ("pass", "")

    canon_tags = page.rel("canonical")
    canon = page.canonical
    if not canon_tags:
        out["canonical"] = ("fail", "no canonical tag")
    elif len({urljoin(url, c.get('href', '')).rstrip('/') for c in canon_tags}) > 1:
        out["canonical"] = ("fail", f"{len(canon_tags)} canonical tags pointing at different URLs")
    elif not canon_tags[0].get("href", "").startswith(("http://", "https://")):
        out["canonical"] = ("warn", f"relative canonical: {canon_tags[0].get('href')}")
    elif urlsplit(canon).netloc.lower() != urlsplit(url).netloc.lower():
        out["canonical"] = ("warn", f"canonical host {urlsplit(canon).netloc} differs from served host {urlsplit(url).netloc}")
    elif canon.rstrip("/") != url.split("#")[0].split("?")[0].rstrip("/"):
        out["canonical"] = ("warn", f"canonical points elsewhere: {canon}")
    else:
        out["canonical"] = ("pass", canon)

    bad_chars = res.decode_errors or page.title.count("�")
    if bad_chars:
        out["charset"] = ("fail", f"{bad_chars} undecodable character(s) (�); the file is not valid "
                                  f"{res.declared_charset or 'UTF-8'}. Title: {page.title[:70]!r}")
    elif not (page.has_charset_meta or res.declared_charset):
        out["charset"] = ("warn", "no charset declared")
    else:
        out["charset"] = ("pass", res.declared_charset or "meta charset")

    out["viewport"] = ("pass", "") if "width=device-width" in page.meta("viewport").replace(" ", "") else ("fail", "no responsive viewport meta")
    out["lang"] = ("pass", page.lang) if page.lang else ("fail", "no lang attribute")

    words = page.words
    # Only blame JavaScript when the page looks like an app shell; a short page with no
    # sign of client rendering is simply short (word_count covers that).
    app_shell = bool(APP_SHELL.search(res.text[:200000])) or sum(1 for s in page.scripts if s["src"]) >= 8
    if words < 50 and app_shell:
        out["ssr_content"] = ("fail", f"only {words} words in the HTML before JavaScript runs")
    elif words < 150 and app_shell:
        out["ssr_content"] = ("warn", f"{words} words in the initial HTML; check that content does not depend on JavaScript")
    else:
        out["ssr_content"] = ("pass", f"{words} words in initial HTML")

    hops = len(res.chain)
    out["redirect_chain"] = ("pass", "") if hops <= 1 else (("warn" if hops == 2 else "fail"), f"{hops} redirects: " + " -> ".join(u for _, u in res.chain))

    if https:
        insecure = [s["src"] for s in page.scripts if s["src"].startswith("http://")]
        insecure += [i.get("src", "") for i in page.images if i.get("src", "").startswith("http://")]
        out["mixed_content"] = ("fail", ", ".join(insecure[:3])) if insecure else ("pass", "")

    path = urlsplit(url).path
    problems = [m for m, bad in (("uppercase", path != path.lower()), ("underscores", "_" in path),
                                 ("over 100 characters", len(url) > 100), ("query string", bool(urlsplit(url).query))) if bad]
    out["url_hygiene"] = ("warn", ", ".join(problems)) if problems else ("pass", "")

    # -------- on-page
    t = len(page.title)
    if not page.title:
        out["title"] = ("fail", "missing title")
    elif page.titles > 1:
        out["title"] = ("warn", f"{page.titles} <title> tags in <head>")
    elif 15 <= t <= 60:
        out["title"] = ("pass", f"{t} chars")
    else:
        out["title"] = ("warn", f"{t} chars: {page.title[:80]!r}")
    d = len(page.meta("description"))
    out["meta_description"] = ("fail", "missing") if not d else (("pass", f"{d} chars") if 70 <= d <= 160 else ("warn", f"{d} chars"))
    h1s = [h for lvl, h in page.headings if lvl == 1]
    out["h1"] = ("pass", h1s[0][:80]) if len(h1s) == 1 else (("fail", "no H1") if not h1s else ("warn", f"{len(h1s)} H1s"))
    skips, prev = [], 0
    for lvl, text in [(l, t) for l, t in page.main_headings if t.strip()]:
        if prev and lvl > prev + 1:
            skips.append(f"H{prev} -> H{lvl} at {text[:40]!r}")
        prev = lvl
    out["heading_order"] = ("warn", "; ".join(skips[:3])) if skips else ("pass", "")

    # -------- content
    noindexed = "noindex" in robots_meta
    if noindexed:
        out["word_count"] = ("na", "noindex page")
    else:
        out["word_count"] = ("pass", f"{words} words") if words >= 300 else (("warn" if words >= 150 else "fail"), f"{words} words")
    if page.lang.lower().startswith("en") or not page.lang:
        f = flesch(page.main_lines)
        if f is None:
            out["readability"] = ("na", "too little text")
        else:
            # Flesch falls with long sentences and with long words. A writer controls the
            # first; the second follows from the subject (technical or medical copy). So a
            # low score with short sentences is a warning, never a failure.
            avg = sentence_length(page.main_lines)
            status = "pass" if f >= 50 else "warn" if (f >= 30 or avg <= 20) else "fail"
            out["readability"] = (status, f"Flesch reading ease {f:.0f}, {avg:.0f} words per sentence"
                                  + ("; low because of long words, not long sentences" if f < 30 and avg <= 20 else ""))
    else:
        out["readability"] = ("na", f"formula is English-only (page is {page.lang})")
    if is_article(page):
        nodes = [n for n in page.nodes() if set(schema.type_list(n)) & {"Article", "BlogPosting", "NewsArticle"}]
        has_author = any(n.get("author") for n in nodes) or bool(page.meta("author")) or bool(re.search(r"\bby\s+[A-Z][a-z]+", page.main_text[:1500]))
        has_date = any(n.get("datePublished") or n.get("dateModified") for n in nodes) or bool(page.times) or bool(page.meta("article:published_time"))
        missing = [m for m, ok in (("author", has_author), ("date", has_date)) if not ok]
        out["author_date"] = ("pass", "") if not missing else (("warn" if len(missing) == 1 else "fail"), "missing " + " and ".join(missing))

    # Headlines on articles are editorial ("The best films of 2026"), not claims about the
    # business, so the check applies to the business's own pages.
    if not noindexed and not is_article(page):
        found = claims(page)
        out["claims"] = ("warn", "; ".join(found)) if found else ("pass", "")

    # -------- schema
    nodes = page.nodes()
    if page.jsonld_errors:
        out["jsonld_present"] = ("fail", "JSON-LD does not parse: " + page.jsonld_errors[0])
    elif not nodes:
        out["jsonld_present"] = ("fail", "no JSON-LD on the page")
    else:
        out["jsonld_present"] = ("pass", ", ".join(sorted(page.types()))[:160])
        v = schema.validate(nodes)
        out["schema_required"] = ("fail", "; ".join(f"{m['type']}: missing {', '.join(m['properties'])}" for m in v["missing_required"][:4])) if v["missing_required"] else ("pass", "")
        out["schema_ids"] = ("fail", "undefined @id: " + ", ".join(v["dangling_ids"][:3])) if v["dangling_ids"] else ("pass", "")
        out["schema_placeholders"] = ("fail", "; ".join(f"{p['type']}: {', '.join(p['found'])}" for p in v["placeholders"][:3])) if v["placeholders"] else ("pass", "")
        out["schema_ratings"] = ("fail", "aggregateRating/review on " + ", ".join(v["self_serving_rating"])) if v["self_serving_rating"] else ("pass", "")
        out["_schema_notes"] = ("info", {"retired": v["retired"], "recommended": v["missing_recommended"]})
    if not is_home and not noindexed:
        out["breadcrumbs"] = ("pass", "") if "BreadcrumbList" in page.types() else ("warn", "no BreadcrumbList")

    # -------- geo
    cit = citability.score_page(page.blocks)
    if noindexed or not cit["passages"]:
        out["citability"] = ("na", "no passages of 25+ words")
    else:
        s = cit["score"]
        best = cit["top"][0]
        out["citability"] = (("pass" if s >= 60 else "warn" if s >= 40 else "fail"),
                             f"score {s}/100 over {cit['passages']} passages; best: {best['score']} under {best['heading'][:50]!r}")
    if words >= 150 and not noindexed:
        q = [h for _, h in page.headings if QUESTION.search(h.strip())]
        out["answer_structure"] = ("pass", f"{len(q)} question heading(s)" + (", FAQPage" if "FAQPage" in page.types() else "")) if (q or "FAQPage" in page.types()) else ("warn", "no question-style headings or FAQ markup")
    restricted = [k for k in ("nosnippet", "max-snippet:0", "noai") if k in robots_meta.replace(" ", "")]
    out["snippet_controls"] = ("fail", ", ".join(restricted)) if restricted else ("pass", "")

    # -------- performance (what can be read from one HTML response)
    # Time to first byte, with web.dev's thresholds. Measured from wherever the audit runs,
    # so distance to the server is included: a hint, not a field measurement.
    ms = res.ttfb_ms or res.elapsed_ms
    out["response_time"] = (("pass" if ms < 800 else "warn" if ms < 1800 else "fail"), f"time to first byte {ms} ms from the auditing machine")
    kb = res.size / 1024
    out["html_size"] = (("pass" if kb < 200 else "warn" if kb < 500 else "fail"), f"{kb:.0f} KB")
    blocking = sum(1 for s in page.scripts if s["in_head"] and s["src"] and not s["async"] and not s["defer"] and s["type"] != "module")
    css = page.stylesheets_in_head
    # A stylesheet or two is normal; synchronous scripts in <head> are the real cost.
    status = "fail" if blocking >= 3 or css >= 20 else "warn" if blocking >= 1 or css >= 6 else "pass"
    out["render_blocking"] = (status,
                              f"{blocking} blocking script(s), {page.stylesheets_in_head} stylesheet(s) in <head>")
    if res.size > 1024:
        enc = res.header("content-encoding")
        out["compression"] = ("pass", enc) if enc else ("fail", "no Content-Encoding")
    host = urlsplit(url).netloc
    third = {urlsplit(s["src"]).netloc for s in page.scripts if s["src"].startswith("http") and urlsplit(s["src"]).netloc != host}
    out["third_party"] = (("pass" if len(third) <= 4 else "warn" if len(third) <= 8 else "fail"), f"{len(third)} host(s): " + ", ".join(sorted(third)[:6]))

    # -------- images
    imgs = page.images
    if imgs:
        no_alt = [(i.get("src") or i.get("data-src") or "(no src)")[:60] for i in imgs if "alt" not in i]
        share = 1 - len(no_alt) / len(imgs)
        out["image_alt"] = (("pass" if share >= 0.95 else "warn" if share >= 0.8 else "fail"), f"{len(no_alt)} of {len(imgs)} without alt" + (": " + ", ".join(no_alt[:3]) if no_alt else ""))
        sized = sum(1 for i in imgs if i.get("width") and i.get("height")) / len(imgs)
        out["image_dimensions"] = (("pass" if sized >= 0.9 else "warn" if sized >= 0.5 else "fail"), f"{sized:.0%} have width and height")
        if len(imgs) > 3:
            lazy = sum(1 for i in imgs if i.get("loading") == "lazy")
            out["image_lazy"] = ("pass", f"{lazy} lazy") if lazy else ("warn", f"none of {len(imgs)} images lazy-load")
        raster = [i.get("src", "").split("?")[0].lower() for i in imgs if i.get("src") and not i.get("src", "").startswith("data:")]
        if raster:
            modern = sum(1 for s in raster if s.endswith((".webp", ".avif", ".svg"))) / len(raster)
            out["image_formats"] = (("pass" if modern >= 0.5 else "warn"), f"{modern:.0%} WebP/AVIF/SVG")

    # -------- links
    internal = {a["abs"] for a in page.anchors if a["internal"] and a["abs"].rstrip("/") != url.rstrip("/")}
    out["internal_links"] = ("pass", f"{len(internal)} internal targets") if len(internal) >= 3 else ("warn" if internal else "fail", f"{len(internal)} internal targets")
    texts = [a["text"].lower() for a in page.anchors if a["http"]]
    if texts:
        generic = [t for t in texts if t in GENERIC_ANCHORS]
        out["anchor_text"] = (("pass" if len(generic) / len(texts) <= 0.1 else "warn"), f"{len(generic)} generic of {len(texts)}")

    # -------- social
    og = [k for k in ("og:title", "og:description", "og:image", "og:url") if not page.meta(k)]
    out["open_graph"] = ("pass", "") if not og else (("fail" if len(og) == 4 else "warn"), "missing " + ", ".join(og))
    out["twitter_card"] = ("pass", page.meta("twitter:card")) if page.meta("twitter:card") else ("warn", "no twitter:card")

    # -------- international
    alts = [l for l in page.links if "alternate" in l.get("rel", "").lower() and l.get("hreflang")]
    if alts:
        codes = [l["hreflang"] for l in alts]
        issues = [f"invalid code {c!r}" for c in codes if not HREFLANG.match(c)]
        if any(not l.get("href", "").startswith("http") for l in alts):
            issues.append("relative href")
        if not any(l.get("href", "").rstrip("/") == url.rstrip("/") for l in alts):
            issues.append("no self-reference")
        if "x-default" not in codes:
            issues.append("no x-default")
        out["hreflang"] = ("pass", ", ".join(codes)) if not issues else ("warn" if issues == ["no x-default"] else "fail", "; ".join(issues))
    return out


def local_checks(page: Page) -> dict:
    """Site-scope local checks, run on the page that carries the LocalBusiness node."""
    out = {}
    node = local_node(page, strict=False)
    if not node:
        return out
    addr = node.get("address") if isinstance(node.get("address"), dict) else {}
    # A service-area business (goes to its customers, publishes no street address) is valid:
    # it needs a locality and areaServed instead of a street, coordinates and a map pin.
    service_area = bool(node.get("areaServed")) and not addr.get("streetAddress")
    if service_area:
        required = (("address locality", bool(addr.get("addressLocality"))), ("telephone", bool(node.get("telephone"))),
                    ("opening hours", bool(node.get("openingHoursSpecification") or node.get("openingHours"))))
    else:
        required = (("address", bool(addr.get("streetAddress") and addr.get("addressLocality"))),
                    ("telephone", bool(node.get("telephone"))), ("geo", bool(node.get("geo"))),
                    ("opening hours", bool(node.get("openingHoursSpecification") or node.get("openingHours"))))
    missing = [p for p, ok in required if not ok]
    label = "/".join(schema.type_list(node)) + (" (service-area business)" if service_area else "")
    out["local_schema"] = ("pass", label) if not missing else (
        "fail" if "address" in missing or len(missing) >= 3 else "warn", "missing " + ", ".join(missing) + (" (service-area business)" if service_area else ""))
    text = page.text
    phone = digits(str(node.get("telephone", "")))[-10:]
    checks = []
    if phone:
        checks.append(("phone", phone in digits(text)))
    if addr.get("postalCode"):
        checks.append(("postal code", str(addr["postalCode"]).replace(" ", "") in text.replace(" ", "")))
    if addr.get("addressLocality"):
        checks.append(("city", str(addr["addressLocality"]).lower() in text.lower()))
    if node.get("name"):
        checks.append(("name", str(node["name"]).lower() in text.lower()))
    absent = [n for n, ok in checks if not ok]
    out["nap_visible"] = ("na", "schema has no NAP to compare") if not checks else (
        ("pass", "") if not absent else ("warn" if len(absent) == 1 else "fail", "in schema but not in visible text: " + ", ".join(absent)))
    out["tel_link"] = ("pass", "") if any(a["href"].startswith("tel:") for a in page.anchors) else ("warn", "no tel: link")
    maps = node.get("hasMap") or any(re.search(r"(google\.[a-z.]+/maps|maps\.app\.goo\.gl|goo\.gl/maps|maps\.apple\.com|openstreetmap\.org)", u)
                                     for u in [a["href"] for a in page.anchors] + page.iframes)
    out["map_link"] = ("pass", "") if maps else (("na", "service-area business: no premises to map") if service_area else ("warn", "no map link, embed or hasMap"))
    geo = node.get("geo") if isinstance(node.get("geo"), dict) else None
    if geo:
        dec = min(len(str(geo.get(k, "")).partition(".")[2]) for k in ("latitude", "longitude"))
        out["geo_precision"] = ("pass", f"{dec} decimals") if dec >= 4 else ("warn", f"only {dec} decimal place(s): accurate to a block or worse")
    return out
