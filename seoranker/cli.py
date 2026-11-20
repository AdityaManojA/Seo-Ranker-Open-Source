"""Command line entry point: `python -m seoranker <command>` or `seo-ranker <command>`."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _out(text: str, path: str | None):
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {path}", file=sys.stderr)
    else:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def _load(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _fetch_page(args):
    from .fetch import fetch
    from .htmlparse import parse
    from .audit import normalise
    res = fetch(normalise(args.url), allow_private=args.allow_private)
    if res.error:
        raise SystemExit(res.error)
    return res, parse(res.text, res.final_url)


# ------------------------------------------------------------------ commands

def cmd_audit(args):
    from . import audit, report
    result = audit.run(args.url, max_pages=args.max_pages, delay=args.delay, allow_private=args.allow_private,
                       psi=args.psi, mirrors=args.mirror, render=args.render, render_pages=args.render_pages, local={"yes": True, "no": False, "auto": None}[args.local],
                       log=(lambda m: print(m, file=sys.stderr)) if not args.quiet else (lambda m: None))
    if args.out:
        base = Path(args.out)
        base.mkdir(parents=True, exist_ok=True)
        (base / "audit.json").write_text(_json(result), encoding="utf-8")
        (base / "audit.md").write_text(report.markdown(result), encoding="utf-8")
        (base / "audit.html").write_text(report.html(result), encoding="utf-8")
        print(f"Score {result['score']}/100 (grade {result['grade']}). Wrote audit.json, audit.md, audit.html to {base}", file=sys.stderr)
    else:
        _out({"json": _json(result), "md": report.markdown(result), "html": report.html(result)}[args.format], None)
    if args.fail_under and result["score"] < args.fail_under:
        raise SystemExit(f"score {result['score']} is under {args.fail_under}")


def cmd_page(args):
    from . import checks, citability
    res, page = _fetch_page(args)
    results = checks.page_checks(res, page, is_home=False)
    results.update(checks.local_checks(page))
    rows = [{"id": k, "status": v[0], "evidence": v[1], "title": checks.REGISTRY[k][3]} for k, v in results.items() if k in checks.REGISTRY]
    _out(_json({"url": res.final_url, "status": res.status, "title": page.title, "description": page.meta("description"),
                "canonical": page.canonical, "words": page.words, "headings": page.headings, "schema_types": sorted(page.types()),
                "checks": rows, "citability": citability.score_page(page.blocks)}), args.out)


def cmd_robots(args):
    from . import robots
    from .fetch import fetch, origin
    from .audit import normalise
    if args.generate:
        return _out(robots.generate(args.sitemap or "", args.disallow, "block" if args.block_ai else "allow", args.block_training), args.out)
    res = fetch(origin(normalise(args.url)) + "/robots.txt", allow_private=args.allow_private)
    parsed = robots.parse(res.text if res.ok else "")
    _out(_json({"status": res.status, "sitemaps": parsed.sitemaps, "content_signals": parsed.content_signals,
                "blocks_all": parsed.blocks_everything("*"), "ai_crawlers": robots.ai_matrix(parsed, args.path)}), args.out)


def cmd_llms(args):
    from . import llmstxt
    from .fetch import fetch, origin
    from .audit import normalise
    if not args.generate:
        res = fetch(origin(normalise(args.url)) + "/llms.txt", allow_private=args.allow_private)
        if not res.ok:
            raise SystemExit(f"no llms.txt (HTTP {res.status or res.error})")
        return _out(_json(llmstxt.validate(res.text)), args.out)
    from . import audit
    result = audit.run(args.url, max_pages=args.max_pages, allow_private=args.allow_private,
                       log=lambda m: print(m, file=sys.stderr))
    pages = [p for p in result["pages"] if p["status"] == 200 and "indexable" not in p["fails"]]
    home = pages[0]
    from .fetch import fetch as f2
    from .htmlparse import parse
    sections = {"Pages": []}
    summary = ""
    for p in pages:
        doc = parse(f2(p["url"], allow_private=args.allow_private).text, p["url"])
        desc = doc.meta("description")
        if p is home:
            summary = desc
        sections["Pages"].append({"title": p["title"] or p["h1"] or p["url"], "url": p["url"], "desc": desc})
    _out(llmstxt.generate(args.name or home["title"], summary, sections), args.out)


def cmd_sitemap(args):
    from . import sitemap
    if args.generate:
        urls = [l.strip() for l in Path(args.generate).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
        return _out(sitemap.generate(urls), args.out)
    from .fetch import fetch
    res = fetch(args.url, allow_private=args.allow_private)
    parsed = sitemap.parse(res.text)
    parsed["bad_lastmod"] = sitemap.bad_lastmods(parsed["urls"])
    parsed["count"] = len(parsed["urls"])
    _out(_json(parsed), args.out)


def cmd_schema(args):
    from . import schema
    if args.generate:
        biz = _load(args.generate)
        return _out(schema.script_tag(schema.graph(schema.website_node(biz), schema.organization_node(biz))), args.out)
    res, page = _fetch_page(args)
    _out(_json({"url": res.final_url, "types": sorted(page.types()), "parse_errors": page.jsonld_errors,
                **schema.validate(page.nodes())}), args.out)


def cmd_citability(args):
    from . import citability
    res, page = _fetch_page(args)
    _out(_json({"url": res.final_url, **citability.score_page(page.blocks)}), args.out)


def cmd_pages(args):
    from . import pagegen
    written = pagegen.build(_load(args.spec), args.out or "public")
    print("\n".join(written))


def cmd_geogrid(args):
    from . import geogrid
    geogrid.main(args)


def cmd_local(args):
    from . import local
    local.main(args)


def cmd_logs(args):
    from . import logs
    _out(_json(logs.analyse(args.file)), args.out)


def cmd_drift(args):
    from . import drift
    if args.action == "compare":
        result = drift.compare(_load(args.before), _load(args.after))
        _out(drift.markdown(result) if args.format == "md" else _json(result), args.out)
        if result["regressions"] and args.fail_on_regression:
            raise SystemExit(1)


def cmd_keywords(args):
    from . import keywords
    words = [l.strip() for l in Path(args.file).read_text(encoding="utf-8").splitlines() if l.strip()]
    _out(_json(keywords.cluster(words)), args.out)


def cmd_indexnow(args):
    from . import indexnow
    urls = [l.strip() for l in Path(args.urls).read_text(encoding="utf-8").splitlines() if l.strip()]
    print(_json(indexnow.submit(args.host, args.key, urls, dry_run=not args.send)))


def cmd_fix(args):
    from . import fix
    business = _load(args.business) if args.business else None
    written = fix.build(_load(args.audit), args.out or "seo-fixes", args.stack, business)
    base = Path(args.out or "seo-fixes")
    print("\n".join(str(base / w) for w in written))


def cmd_render(args):
    from . import render
    from .audit import normalise
    _out(_json(render.compare(normalise(args.url), allow_private=args.allow_private)), args.out)


def cmd_gsc(args):
    from . import gsc
    gsc.main(args)


def cmd_trend(args):
    from . import trend
    result = trend.collect(args.folder)
    if args.format == "html":
        _out(trend.html(result), args.out)
    else:
        _out(trend.markdown(result) if args.format == "md" else _json(result), args.out)


def cmd_checks(args):
    from .checks import CATEGORY_WEIGHTS, REGISTRY
    _out(_json({"category_weights": CATEGORY_WEIGHTS,
                "checks": [{"id": k, "category": v[0], "weight": v[1], "scope": v[2], "title": v[3], "fix": v[4]} for k, v in REGISTRY.items()]}), args.out)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="seo-ranker", description="Deterministic SEO, AI-search (GEO) and local SEO toolkit. No API keys needed.")
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, fn, help_, url=False):
        s = sub.add_parser(name, help=help_)
        s.set_defaults(fn=fn)
        if url:
            s.add_argument("url")
        s.add_argument("--out", help="write to this file (or folder for `audit` and `pages`)")
        s.add_argument("--allow-private", action="store_true", help="allow localhost and private addresses (your own dev server)")
        return s

    s = add("audit", cmd_audit, "crawl a site, run every check, score it", url=True)
    s.add_argument("--max-pages", type=int, default=25)
    s.add_argument("--delay", type=float, default=0.5, help="seconds between requests")
    s.add_argument("--psi", action="store_true", help="also query PageSpeed Insights for Core Web Vitals")
    s.add_argument("--local", choices=["auto", "yes", "no"], default="auto", help="score local SEO (auto: when LocalBusiness schema is found)")
    s.add_argument("--format", choices=["md", "json", "html"], default="md")
    s.add_argument("--fail-under", type=int, default=0, help="exit non-zero below this score (for CI)")
    s.add_argument("--render", action="store_true", help="also render pages in a local Chrome/Edge and compare with the raw HTML")
    s.add_argument("--render-pages", type=int, default=5, help="how many pages to render (default 5)")
    s.add_argument("--mirror", action="append", default=[], metavar="URL",
                   help="another hostname serving the same site (repeatable); checked for a redirect or canonical")
    s.add_argument("--quiet", action="store_true")

    add("page", cmd_page, "run the page-level checks on one URL", url=True)
    add("citability", cmd_citability, "score a page's passages for AI citation", url=True)

    s = add("robots", cmd_robots, "inspect or generate robots.txt, with the AI crawler matrix")
    s.add_argument("url", nargs="?", default="")
    s.add_argument("--path", default="/")
    s.add_argument("--generate", action="store_true")
    s.add_argument("--sitemap")
    s.add_argument("--disallow", action="append", default=[])
    s.add_argument("--block-ai", action="store_true", help="block every AI crawler")
    s.add_argument("--block-training", action="store_true", help="block training crawlers, keep AI search and assistants")

    s = add("llms", cmd_llms, "validate or generate llms.txt", url=True)
    s.add_argument("--generate", action="store_true")
    s.add_argument("--name")
    s.add_argument("--max-pages", type=int, default=30)

    s = add("sitemap", cmd_sitemap, "validate a sitemap URL, or generate one from a list of URLs")
    s.add_argument("url", nargs="?", default="")
    s.add_argument("--generate", metavar="URLS.txt")

    s = add("schema", cmd_schema, "validate a page's JSON-LD, or generate it from a business profile")
    s.add_argument("url", nargs="?", default="")
    s.add_argument("--generate", metavar="business.json")

    s = add("pages", cmd_pages, "build static, schema-rich topic pages plus sitemap, robots.txt and llms.txt from a JSON spec")
    s.add_argument("spec")

    s = add("geogrid", cmd_geogrid, "local rank grid: plan points, render the heatmap, compare runs")
    s.add_argument("action", choices=["plan", "render", "compare", "fetch"])
    s.add_argument("inputs", nargs="*")
    s.add_argument("--lat", type=float)
    s.add_argument("--lng", type=float)
    s.add_argument("--size", type=int, default=7, help="grid is size x size")
    s.add_argument("--spacing-km", type=float, default=1.0)
    s.add_argument("--keyword", default="")
    s.add_argument("--business", default="", help="business name to find in results (fetch)")
    s.add_argument("--place-id", default="")

    s = add("local", cmd_local, "local SEO helpers: NAP consistency, citation plan, review links")
    s.add_argument("action", choices=["nap", "citations", "review-link"])
    s.add_argument("profile", nargs="?", help="business.json")
    s.add_argument("--urls", help="file with one listing URL per line (nap)")
    s.add_argument("--country", default="")
    s.add_argument("--place-id", default="")
    s.add_argument("--phone", default="", help="customer phone for a WhatsApp review request link")

    s = add("logs", cmd_logs, "count search-engine and AI-crawler hits in a server access log")
    s.add_argument("file")

    s = add("drift", cmd_drift, "compare two audit.json files and list regressions")
    s.add_argument("action", choices=["compare"])
    s.add_argument("before")
    s.add_argument("after")
    s.add_argument("--format", choices=["md", "json"], default="md")
    s.add_argument("--fail-on-regression", action="store_true")

    s = add("keywords", cmd_keywords, "group a keyword list into topic clusters with intent labels")
    s.add_argument("file")

    s = add("indexnow", cmd_indexnow, "submit changed URLs to IndexNow (Bing, Yandex and others); dry run unless --send")
    s.add_argument("--host", required=True)
    s.add_argument("--key", required=True)
    s.add_argument("--urls", required=True)
    s.add_argument("--send", action="store_true")

    s = add("fix", cmd_fix, "write the files and config snippets that fix an audit's findings (changes nothing on the site)")
    s.add_argument("audit", help="audit.json from `audit --out`")
    s.add_argument("--stack", default="", help="hosting: firebase, netlify, vercel, nginx, apache, cloudflare (default: all)")
    s.add_argument("--business", help="business.json, to generate structured data from confirmed facts")

    add("render", cmd_render, "compare a page's raw HTML with what a headless browser renders (needs Chrome or Edge)", url=True)

    s = add("gsc", cmd_gsc, "Search Console: top queries and pages, quick wins, cannibalisation, URL inspection")
    s.add_argument("action", choices=["report", "inspect", "sites"])
    s.add_argument("site", nargs="?", default="", help="property, e.g. sc-domain:example.com or https://example.com/")
    s.add_argument("--days", type=int, default=28)
    s.add_argument("--url", action="append", default=[], help="URL to inspect (repeatable)")
    s.add_argument("--rows", metavar="FILE", help="analyse an exported JSON of rows instead of calling the API")
    s.add_argument("--format", choices=["md", "json"], default="md")

    s = add("trend", cmd_trend, "score history from a folder of audit.json files")
    s.add_argument("folder")
    s.add_argument("--format", choices=["md", "json", "html"], default="md")

    add("checks", cmd_checks, "print every check with its category and weight")
    return p


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
