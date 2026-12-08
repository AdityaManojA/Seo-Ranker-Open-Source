"""Crawl a site, run every check, and score it."""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from urllib.parse import quote, urldefrag, urlsplit, urlunsplit

from . import __version__, checks, llmstxt, robots as robots_mod, sitemap as sitemap_mod
from .checks import CATEGORY_NAMES, CATEGORY_WEIGHTS, REGISTRY
from .fetch import fetch, origin
from .htmlparse import WORD, parse

SKIP_EXT = re.compile(r"\.(jpe?g|png|gif|webp|avif|svg|ico|pdf|zip|gz|mp4|webm|mp3|css|js|json|xml|txt|woff2?|ttf)$", re.I)
PSI = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
CWV = {"LARGEST_CONTENTFUL_PAINT_MS": ("LCP", 2500, 4000, "ms"),
       "INTERACTION_TO_NEXT_PAINT": ("INP", 200, 500, "ms"),
       "CUMULATIVE_LAYOUT_SHIFT_SCORE": ("CLS", 10, 25, "/100")}


def normalise(url: str) -> str:
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    p = urlsplit(url)
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path or "/", p.query, ""))


def key(url: str) -> str:
    """Identity of a URL for de-duplication: host without www, path without trailing slash."""
    p = urlsplit(url)
    return p.netloc.lower().removeprefix("www.") + (p.path.rstrip("/") or "/") + ("?" + p.query if p.query else "")


def robots_target(url: str) -> str:
    """The part of a URL robots.txt rules match against: path plus query (RFC 9309)."""
    p = urlsplit(url)
    return (p.path or "/") + ("?" + p.query if p.query else "")


def site_checks(home_url: str, home_res, home_page, opts: dict) -> tuple[dict, dict]:
    """Checks that are true of the whole site. Returns (results, context)."""
    out, ctx = {}, {}
    kw = {"timeout": opts["timeout"], "allow_private": opts["allow_private"]}

    def get(url, **extra):  # every request to the site waits its turn, like the crawl
        time.sleep(opts["delay"])
        return fetch(url, **{**kw, **extra})
    base = origin(home_res.final_url)
    host = urlsplit(base).netloc

    http = get("http://" + host + "/")
    if not home_res.final_url.startswith("https://"):
        out["https"] = ("fail", f"site is served from {home_res.final_url}")
    elif http.error:
        out["https"] = ("pass", "HTTPS only; port 80 closed")
    elif http.final_url.startswith("https://"):
        out["https"] = ("pass", "http:// redirects to https://")
    else:
        out["https"] = ("fail", "http:// serves content without redirecting to https://")

    alt_host = host[4:] if host.startswith("www.") else "www." + host
    if host.count(".") >= 1 and not re.fullmatch(r"[\d.:]+|localhost(:\d+)?", host):
        alt = get(f"https://{alt_host}/")
        if alt.error and not host.startswith("www.") and host.count(".") >= 2:
            # a subdomain such as name.web.app or shop.example.com has no www twin to consolidate
            out["host_consolidation"] = ("na", f"{host} is a subdomain; no www variant exists")
        elif alt.error:
            out["host_consolidation"] = ("warn", f"{alt_host} does not load ({alt.error[:80]}); links to it will fail")
        elif urlsplit(alt.final_url).netloc == host:
            out["host_consolidation"] = ("pass", f"{alt_host} redirects to {host}")
        else:
            canon_host = urlsplit(home_page.canonical).netloc if home_page.canonical else ""
            out["host_consolidation"] = ("warn" if canon_host else "fail",
                                         f"both {host} and {alt_host} serve the site without a redirect"
                                         + (f"; canonical names {canon_host}" if canon_host else " and no canonical picks one"))

    # Mirrors: hostnames that serve the same site. Firebase serves every site on both
    # <name>.web.app and <name>.firebaseapp.com; other mirrors are passed with --mirror.
    mirrors = list(opts.get("mirrors") or [])
    for a, b in ((".web.app", ".firebaseapp.com"), (".firebaseapp.com", ".web.app")):
        if host.endswith(a):
            mirrors.append("https://" + host[: -len(a)] + b + "/")
    problems, checked = [], []
    for m in dict.fromkeys(mirrors):
        m = normalise(m)
        mhost = urlsplit(m).netloc
        if mhost == host:
            continue
        r = get(m)
        checked.append(mhost)
        if r.error or r.status >= 400:
            continue  # not serving anything: nothing to consolidate
        if urlsplit(r.final_url).netloc == host:
            continue  # redirects to the main host
        mp = parse(r.text, r.final_url)
        if urlsplit(mp.canonical).netloc != host:
            problems.append(f"{mhost} serves HTTP {r.status} with " + (f"canonical {mp.canonical}" if mp.canonical else "no canonical"))
    if checked:
        out["mirror_hosts"] = ("pass", "checked " + ", ".join(checked)) if not problems else ("fail", "; ".join(problems))

    rb = get(base + "/robots.txt")
    robots = robots_mod.parse(rb.text if rb.ok and "<html" not in rb.text[:300].lower() else "")
    ctx["robots"] = robots
    if not rb.ok or "<html" in rb.text[:300].lower():
        out["robots_txt"] = ("warn", f"no robots.txt (HTTP {rb.status or rb.error})")
    elif robots.blocks_everything("*") or robots.blocks_everything("Googlebot"):
        out["robots_txt"] = ("fail", "robots.txt disallows the whole site")
    else:
        out["robots_txt"] = ("pass", f"{len(robots.groups)} group(s), {len(robots.sitemaps)} sitemap line(s)")

    # sitemap
    candidates = robots.sitemaps or [base + "/sitemap.xml"]
    urls, problems, found = [], [], False
    queue = list(candidates[:5])
    seen_maps = set()
    partial = []
    while queue and len(seen_maps) < 20:
        sm_url = queue.pop(0)
        if sm_url in seen_maps:
            continue
        seen_maps.add(sm_url)
        if not sm_url.startswith(("http://", "https://")):
            problems.append(f"robots.txt Sitemap line is not an absolute URL: {sm_url!r}")
            continue
        # The sitemap protocol allows 50 MB uncompressed per file.
        sm = get(sm_url, max_bytes=52 * 1024 * 1024, timeout=max(kw["timeout"], 60))
        if sm.status in (401, 403, 429):
            partial.append(f"{sm_url} refused this crawler (HTTP {sm.status})")
            continue
        if not sm.ok:
            problems.append(f"{sm_url}: HTTP {sm.status or sm.error}")
            continue
        if sm.truncated:
            partial.append(f"{sm_url} is over the 50 MB limit")
        parsed = sitemap_mod.parse(sm.body or sm.text)
        if parsed["kind"] == "invalid" and (sm.truncated or not sm.text.strip()):
            continue
        if parsed["kind"] == "invalid":
            problems.append(f"{sm_url}: {parsed['error']}")
            continue
        found = True
        queue += parsed["sitemaps"]
        urls += parsed["urls"]
    ctx["sitemap_urls"] = [u["loc"] for u in urls]
    if not found and partial and not problems:
        out["sitemap"] = ("na", "; ".join(partial[:2]))
    elif not found:
        out["sitemap"] = ("fail", "; ".join(problems[:2]) or "no sitemap found")
    else:
        # A few URLs on sister subdomains are common in index files; it is a problem when
        # most of the sitemap names another host (for example the apex while the site is on www).
        foreign = [u for u in urls if urlsplit(u["loc"]).netloc != host]
        if urls and len(foreign) / len(urls) > 0.5:
            other_host = sorted({urlsplit(u["loc"]).netloc for u in foreign})
            problems.append(f"most URLs are on {', '.join(other_host[:2])} but the site is served from {host}")
        if not robots.sitemaps:
            problems.append("not referenced in robots.txt")
        bad = sitemap_mod.bad_lastmods(urls)
        if bad:
            problems.append(f"{len(bad)} invalid lastmod value(s)")
        if not urls:
            problems.append("contains no URLs")
        out["sitemap"] = ("pass", f"{len(urls)} URLs") if not problems else ("warn", f"{len(urls)} URLs; " + "; ".join(problems[:3]))

    probe = get(f"{base}/seo-ranker-404-probe-{uuid.uuid4().hex[:10]}")
    if probe.error and not probe.status:
        out["soft_404"] = ("na", probe.error)
    elif probe.status in (404, 410):
        out["soft_404"] = ("pass", f"HTTP {probe.status}")
    elif probe.status >= 400:
        out["soft_404"] = ("pass", f"HTTP {probe.status} (an error status, though 404 is clearer)")
    else:
        out["soft_404"] = ("fail", f"a made-up URL returns HTTP {probe.status}")

    wanted = {"strict-transport-security": "HSTS", "x-content-type-options": "X-Content-Type-Options",
              "content-security-policy": "CSP", "referrer-policy": "Referrer-Policy"}
    missing = [name for h, name in wanted.items() if not home_res.header(h)]
    out["security_headers"] = (("pass" if not missing else "warn" if len(missing) <= 2 else "fail"),
                               "missing " + ", ".join(missing) if missing else "")

    # trust pages
    targets = " ".join((a["abs"] + " " + a["text"]).lower() for a in home_page.anchors if a["internal"])
    absent = [n for n, pat in (("about", r"about|our-story|who-we-are|team"), ("contact", r"contact|get-in-touch|find-us|visit-us|locations?\b|directions"),
                               ("privacy", r"privacy")) if not re.search(pat, targets)]
    out["trust_pages"] = ("pass", "") if not absent else ("warn" if len(absent) == 1 else "fail", "not linked: " + ", ".join(absent))

    # entity
    ents = [n for n in home_page.nodes() if "Organization" in checks.schema.type_list(n) or checks.schema.is_local(n)
            or set(checks.schema.type_list(n)) & {"Person", "Corporation", "NGO", "EducationalOrganization"}]
    if not ents:
        out["entity_node"] = ("fail", "home page has no Organization, LocalBusiness or Person node")
    else:
        e = ents[0]
        same = e.get("sameAs") or []
        same = [same] if isinstance(same, str) else same
        gaps = [g for g, ok in (("logo", bool(e.get("logo") or e.get("image"))), ("2+ sameAs profiles", len(same) >= 2)) if not ok]
        out["entity_node"] = ("pass", f"{'/'.join(checks.schema.type_list(e))}, {len(same)} sameAs") if not gaps else ("warn", "missing " + ", ".join(gaps))

    # AI crawlers
    matrix = robots_mod.ai_matrix(robots)
    ctx["ai_matrix"] = matrix
    blocked_answer = [c["token"] for c in matrix if not c["allowed"] and c["purpose"] in ("search", "user") and c["tier"] <= 2]
    blocked_train = [c["token"] for c in matrix if not c["allowed"] and c["purpose"] == "training"]
    ev = (f"blocked from answers: {', '.join(blocked_answer)}" if blocked_answer else "all AI search and assistant bots allowed")
    if blocked_train:
        ev += f"; training crawlers blocked (a policy choice, not a defect): {', '.join(blocked_train)}"
    out["ai_search_bots"] = ("fail" if blocked_answer else "pass", ev)

    ll = get(base + "/llms.txt")
    if not ll.ok or "<html" in ll.text[:300].lower():
        out["llms_txt"] = ("warn", "no /llms.txt")
    else:
        v = llmstxt.validate(ll.text)
        out["llms_txt"] = ("pass", f"{v['links']} links in {v['sections']} sections") if v["valid"] else ("warn", "; ".join(v["issues"][:3]))

    # field + lab performance (optional)
    out.update(pagespeed(home_res.final_url, opts))
    return out, ctx


def pagespeed(url: str, opts: dict) -> dict:
    """PageSpeed Insights: real-user Core Web Vitals plus the Lighthouse score. Skipped
    (status `na`) unless asked for, and `na` again if the API is unavailable."""
    key_ = opts.get("psi_key") or os.environ.get("PAGESPEED_API_KEY", "")
    if not (opts.get("psi") or key_):
        why = "not measured: run with --psi (set PAGESPEED_API_KEY to avoid rate limits)"
        return {"core_web_vitals": ("na", why), "lab_performance": ("na", why)}
    res = fetch(f"{PSI}?url={quote(url, safe='')}&strategy=mobile&category=performance" + (f"&key={key_}" if key_ else ""),
                timeout=90, headers={"Accept": "application/json"})
    if not res.ok:
        why = f"PageSpeed API returned HTTP {res.status or res.error}"
        return {"core_web_vitals": ("na", why), "lab_performance": ("na", why)}
    try:
        data = json.loads(res.text)
    except ValueError:
        why = "PageSpeed API returned a response that is not JSON"
        return {"core_web_vitals": ("na", why), "lab_performance": ("na", why)}
    out = {}
    metrics = (data.get("loadingExperience") or {}).get("metrics") or {}
    rows, worst = [], "pass"
    for k, (name, good, poor, unit) in CWV.items():
        if k in metrics:
            p = metrics[k]["percentile"]
            state = "pass" if p <= good else "warn" if p <= poor else "fail"
            worst = max(worst, state, key=["pass", "warn", "fail"].index)
            rows.append(f"{name} {p / 100 if unit == '/100' else p}{'' if unit == '/100' else ' ms'} ({state})")
    out["core_web_vitals"] = (worst, "p75 field data: " + ", ".join(rows)) if rows else ("na", "not enough real-user traffic for field data")
    score = ((data.get("lighthouseResult") or {}).get("categories") or {}).get("performance", {}).get("score")
    if score is None:
        out["lab_performance"] = ("na", "no Lighthouse result")
    else:
        s = round(score * 100)
        audits = data["lighthouseResult"].get("audits", {})
        lcp = audits.get("largest-contentful-paint", {}).get("displayValue", "?")
        tbt = audits.get("total-blocking-time", {}).get("displayValue", "?")
        out["lab_performance"] = (("pass" if s >= 90 else "warn" if s >= 50 else "fail"), f"Lighthouse mobile {s}/100, LCP {lcp}, TBT {tbt}")
    return out


def shingles(text: str, k: int = 5) -> set:
    w = [x.lower() for x in WORD.findall(text)]
    return {" ".join(w[i:i + k]) for i in range(0, max(0, len(w) - k + 1), 2)}


def cross_checks(pages: dict, ctx: dict, opts: dict, complete: bool) -> dict:
    """Checks that compare pages with each other. pages: {url: (res, page)}."""
    out = {}
    ok = {u: p for u, (r, p) in pages.items() if r.status == 200 and "noindex" not in p.meta("robots").lower()}
    # A page whose canonical names another URL has already declared itself a duplicate;
    # comparing it with its target would report the thing it correctly handles.
    ok = {u: p for u, p in ok.items() if not p.canonical or key(p.canonical) == key(u)}

    for cid, getter in (("unique_titles", lambda p: p.title), ("unique_descriptions", lambda p: p.meta("description"))):
        groups = defaultdict(list)
        for u, p in ok.items():
            if getter(p):
                groups[getter(p).strip().lower()].append(u)
        dupes = [us for us in groups.values() if len(us) > 1]
        if len(ok) < 2:
            out[cid] = ("na", "one page audited", [])
        else:
            out[cid] = ("pass", "", []) if not dupes else ("fail", f"{len(dupes)} value(s) shared by {sum(map(len, dupes))} pages", [u for us in dupes for u in us])

    sh = {u: shingles(p.main_text) for u, p in ok.items() if p.words >= 150}
    urls = list(sh)[:150]
    near = []
    for i, a in enumerate(urls):
        for b in urls[i + 1:]:
            inter = len(sh[a] & sh[b])
            if inter and inter / len(sh[a] | sh[b]) > 0.8:
                near.append((a, b))
    out["duplicate_content"] = ("na", "fewer than two text pages", []) if len(urls) < 2 else (
        ("pass", "", []) if not near else ("fail", f"{len(near)} near-duplicate pair(s), e.g. {near[0][0]} = {near[0][1]}", sorted({u for pair in near for u in pair})))

    # broken internal links
    status = {key(u): r.status for u, (r, _) in pages.items()}
    for u, (r, _) in pages.items():
        status.setdefault(key(r.final_url), r.status)
    unknown, sources = [], defaultdict(list)
    for u, p in ok.items():
        for a in p.anchors:
            if a["internal"] and not SKIP_EXT.search(urlsplit(a["abs"]).path):
                sources[a["abs"]].append(u)
                if key(a["abs"]) not in status and a["abs"] not in unknown:
                    unknown.append(a["abs"])
    timeouts = 0
    rb = ctx.get("robots")
    unknown = [l for l in unknown if rb is None or rb.allowed("seo-ranker", robots_target(l))]
    for link in unknown[: opts["link_checks"]]:
        if timeouts >= 3:
            break  # the server is not answering; do not spend minutes proving it
        r = fetch(link, method="HEAD", timeout=opts["timeout"], allow_private=opts["allow_private"])
        if r.status in (403, 405, 501):
            r = fetch(link, timeout=opts["timeout"], allow_private=opts["allow_private"])
        timeouts = timeouts + 1 if (r.error and not r.status) else 0
        # 0 (no answer) and 429 (rate limited) say nothing about the link itself.
        status[key(link)] = None if r.status in (0, 429) else r.status
        time.sleep(opts["delay"])
    broken = sorted({l for l in sources if (status.get(key(l)) or 200) >= 400})
    out["broken_links"] = ("pass", f"{len(sources)} internal links checked", []) if not broken else (
        "fail", "; ".join(f"{b} (HTTP {status[key(b)]}, linked from {sources[b][0]})" for b in broken[:5]), broken)

    sm = [u for u in ctx.get("sitemap_urls", []) if not SKIP_EXT.search(urlsplit(u).path)]
    if sm and complete:
        linked = {key(l) for l in sources} | {key(opts["start"])}
        orphans = [u for u in sm if key(u) not in linked]
        out["orphan_pages"] = ("pass", "", []) if not orphans else ("warn", f"{len(orphans)} sitemap URL(s) with no internal link", orphans)
    else:
        out["orphan_pages"] = ("na", "needs a sitemap and a complete crawl (raise --max-pages)", [])

    # hreflang reciprocity
    alt = {}
    for u, p in ok.items():
        hl = {l["hreflang"]: l.get("href", "") for l in p.links if "alternate" in l.get("rel", "").lower() and l.get("hreflang")}
        if hl:
            alt[key(u)] = {key(h) for c, h in hl.items() if c != "x-default"}
    if alt:
        missing = [f"{a} -> {b}" for a, targets in alt.items() for b in targets if b in alt and a not in alt[b] and a != b]
        out["hreflang_reciprocal"] = ("pass", "", []) if not missing else ("fail", "no return link: " + "; ".join(missing[:4]), [])
    return out


def crawl(start: str, home_res, ctx: dict, opts: dict, log) -> tuple[dict, bool]:
    robots = ctx["robots"]
    host = urlsplit(home_res.final_url).netloc.lower().removeprefix("www.")
    pages = {home_res.final_url: (home_res, parse(home_res.text, home_res.final_url))}
    seen = {key(home_res.final_url), key(start)}
    queue = [a["abs"] for a in pages[home_res.final_url][1].anchors if a["internal"]] + ctx.get("sitemap_urls", [])
    while queue and len(pages) < opts["max_pages"]:
        url = urldefrag(queue.pop(0))[0]
        parts = urlsplit(url)
        if key(url) in seen or parts.netloc.lower().removeprefix("www.") != host or SKIP_EXT.search(parts.path):
            continue
        seen.add(key(url))
        if not robots.allowed("seo-ranker", robots_target(url)):
            continue
        time.sleep(opts["delay"])
        res = fetch(url, timeout=opts["timeout"], allow_private=opts["allow_private"])
        if res.retried_after_429:
            opts["delay"] = min(5.0, max(1.0, opts["delay"] * 2))  # the server asked us to slow down
            log(f"  rate-limited; waiting {opts['delay']}s between requests from now on")
        if res.error and not res.status:
            log(f"  ! {url}: {res.error}")
            continue
        if "html" not in res.header("content-type") and res.status == 200:
            continue
        if key(res.final_url) != key(url):
            if key(res.final_url) in seen:
                continue
            seen.add(key(res.final_url))
        page = parse(res.text, res.final_url)
        pages[res.final_url] = (res, page)
        log(f"  [{len(pages)}/{opts['max_pages']}] {res.status} {res.final_url}")
        queue += [a["abs"] for a in page.anchors if a["internal"]]
    remaining = [u for u in queue if key(u) not in seen and not SKIP_EXT.search(urlsplit(u).path)]
    return pages, not remaining


def run(url: str, **options) -> dict:
    opts = {"max_pages": 25, "delay": 0.5, "timeout": 20, "allow_private": False, "psi": False, "psi_key": "", "mirrors": [], "render": False, "render_pages": 5,
            "link_checks": 60, "local": None, "log": lambda m: None, **options}
    log = opts["log"]
    start = normalise(url)
    opts["start"] = start
    home_res = fetch(start, timeout=opts["timeout"], allow_private=opts["allow_private"])
    if home_res.status in (401, 403, 429) or (home_res.status == 503 and "cloudflare" in home_res.header("server").lower()):
        raise SystemExit(f"{start} refused this crawler (HTTP {home_res.status}). Many sites block unidentified bots at the "
                         "firewall. If it is your site, allow the seo-ranker user agent or audit a staging copy.")
    if home_res.error or home_res.status >= 400:
        raise SystemExit(f"Could not fetch {start}: {home_res.error or 'HTTP %s' % home_res.status}")
    home_page = parse(home_res.text, home_res.final_url)
    log(f"Auditing {home_res.final_url}")

    site_results, ctx = site_checks(start, home_res, home_page, opts)
    asked = ctx["robots"].crawl_delay("seo-ranker")
    if asked > opts["delay"]:
        opts["delay"] = asked
        log(f"  robots.txt asks for a Crawl-delay of {asked:g}s; waiting that long between requests")
    pages, complete = crawl(start, home_res, ctx, opts, log) if opts["max_pages"] > 1 else ({home_res.final_url: (home_res, home_page)}, False)

    per_page = {u: checks.page_checks(r, p, is_home=(u == home_res.final_url)) for u, (r, p) in pages.items()}
    if opts.get("render"):
        from . import render
        for i, (u, (r, p)) in enumerate(pages.items()):
            if r.status != 200:
                continue
            if i >= opts.get("render_pages", 5):
                per_page[u]["render_parity"] = ("na", "beyond --render-pages")
                continue
            html, err = render.rendered_html(u, allow_private=opts["allow_private"])
            if err:
                per_page[u]["render_parity"] = ("na", err)
                continue
            log(f"  rendered {u}")
            per_page[u]["render_parity"] = render.parity(render.summary(p), render.summary(parse(html, u)))
    local_page = next((p for _, p in pages.values() if checks.local_node(p, strict=not opts["local"])), None)
    if local_page is not None and opts["local"] is not False:
        site_results.update(checks.local_checks(local_page))
    elif opts["local"]:
        site_results["local_schema"] = ("fail", "no LocalBusiness node found on any audited page")
    cross = cross_checks(pages, ctx, opts, complete)
    # Servers that compress only with brotli send nothing compressed to a client that
    # cannot decode it (this one). Ask once whether brotli is offered before failing.
    if any(res.get("compression", ("",))[0] == "fail" for res in per_page.values()):
        br = fetch(home_res.final_url, method="HEAD", timeout=opts["timeout"], allow_private=opts["allow_private"],
                   headers={"Accept-Encoding": "br, gzip"})
        if br.header("content-encoding"):
            for res in per_page.values():
                if res.get("compression", ("",))[0] == "fail":
                    res["compression"] = ("pass", br.header("content-encoding"))

    findings, notes = [], {"retired_schema": {}, "schema_recommended": {}}
    for cid, (cat, weight, scope, title, fix) in REGISTRY.items():
        if scope == "site":
            if cid not in site_results:
                continue
            status, evidence = site_results[cid]
            earned, urls, measured = {"pass": 1, "warn": 0.5, "fail": 0, "na": 0}[status], [], status != "na"
        elif scope == "cross":
            if cid not in cross:
                continue
            status, evidence, urls = cross[cid]
            earned, measured = {"pass": 1, "warn": 0.5, "fail": 0, "na": 0}[status], status != "na"
        else:
            rows = [(u, *res[cid]) for u, res in per_page.items() if cid in res]
            real = [r for r in rows if r[1] != "na"]
            if not rows:
                continue
            if not real:
                status, evidence, urls, earned, measured = "na", rows[0][2], [], 0, False
            else:
                earned = sum({"pass": 1, "warn": 0.5, "fail": 0}[s] for _, s, _ in real) / len(real)
                bad = [r for r in real if r[1] != "pass"]
                status = "fail" if any(r[1] == "fail" for r in real) else "warn" if bad else "pass"
                urls = [r[0] for r in sorted(bad, key=lambda r: r[1])]
                evidence = (f"{len(bad)} of {len(real)} pages; e.g. {bad[0][2]}" if len(real) > 1 else bad[0][2]) if bad else (real[0][2] if len(real) == 1 else f"all {len(real)} pages")
                measured = True
        findings.append({"id": cid, "category": cat, "weight": weight, "scope": scope, "status": status, "title": title,
                         "evidence": evidence, "fix": fix if status in ("warn", "fail") else "",
                         "urls": urls[:25], "earned": round(earned, 3), "measured": measured,
                         "impact": 0})
    for u, res in per_page.items():
        if "_schema_notes" in res:
            for r in res["_schema_notes"][1]["retired"]:
                notes["retired_schema"][r["type"]] = r["note"]
            for r in res["_schema_notes"][1]["recommended"]:
                notes["schema_recommended"].setdefault(r["type"], sorted(r["properties"]))

    # A category counts in proportion to how much of it could be measured, so a category
    # judged on a few proxy checks (performance without field data) cannot swing the score.
    categories = {}
    for cat in CATEGORY_WEIGHTS:
        every = [f for f in findings if f["category"] == cat]
        rows = [f for f in every if f["measured"]]
        total = sum(f["weight"] for f in rows)
        if total:
            coverage = total / sum(f["weight"] for f in every)
            categories[cat] = {"name": CATEGORY_NAMES[cat], "score": round(100 * sum(f["weight"] * f["earned"] for f in rows) / total),
                               "weight": round(CATEGORY_WEIGHTS[cat] * coverage, 1), "nominal_weight": CATEGORY_WEIGHTS[cat],
                               "checks": len(rows), "measured_weight": total,
                               "unmeasured": [f["id"] for f in every if not f["measured"]]}
    wsum = sum(c["weight"] for c in categories.values())
    overall = round(sum(c["score"] * c["weight"] for c in categories.values()) / wsum) if wsum else 0
    for f in findings:  # points of the overall score this finding costs
        if f["measured"]:
            c = categories[f["category"]]
            f["impact"] = round(100 * f["weight"] * (1 - f["earned"]) / c["measured_weight"] * c["weight"] / wsum, 1)
    unmeasured = [f["id"] for f in findings if not f["measured"]]
    return {
        "tool": "seo-ranker", "version": __version__, "scoring_version": 1,
        "url": home_res.final_url, "audited_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pages_audited": len(pages), "crawl_complete": complete,
        "score": overall, "grade": grade(overall), "categories": categories,
        "unmeasured": unmeasured, "notes": notes,
        "findings": sorted(findings, key=lambda f: -f["impact"]),
        "ai_crawlers": [{k: c[k] for k in ("token", "owner", "purpose", "allowed", "explicit")} for c in ctx.get("ai_matrix", [])],
        "pages": [{"url": u, "status": r.status, "title": p.title, "words": p.words, "h1": next((h for l, h in p.headings if l == 1), ""),
                   "description": p.meta("description"), "canonical": p.canonical, "lang": p.lang,
                   "noindex": "noindex" in (p.meta("robots") + r.header("x-robots-tag")).lower(),
                   "types": sorted(p.types()), "fails": sorted(c for c, v in per_page[u].items() if v[0] == "fail"),
                   "warns": sorted(c for c, v in per_page[u].items() if v[0] == "warn")}
                  for u, (r, p) in pages.items()],
    }


def grade(score: int) -> str:
    return "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 55 else "F"
