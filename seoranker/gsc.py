"""Google Search Console: the outcome data an on-site audit cannot see.

Auth: an OAuth access token with the `webmasters.readonly` scope, in the environment as
GSC_ACCESS_TOKEN. One way to get it:

    gcloud auth application-default login --scopes=https://www.googleapis.com/auth/webmasters.readonly,https://www.googleapis.com/auth/cloud-platform
    set GSC_ACCESS_TOKEN=<output of: gcloud auth application-default print-access-token>

The analysis functions take plain rows, so an exported JSON (`--rows`) works without any
credentials: [{"keys": [query, page], "clicks", "impressions", "ctr", "position"}, ...].
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote

API = "https://www.googleapis.com/webmasters/v3"
INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"


def _call(url: str, token: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 method="POST" if body is not None else "GET",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise SystemExit(f"Search Console API returned HTTP {exc.code}: {detail}")


def fetch_rows(site: str, token: str, days: int = 28, row_limit: int = 25000) -> list:
    # Search Console data lags about two days; end there so the window is complete.
    end = date.today() - timedelta(days=2)
    start = end - timedelta(days=days - 1)
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "dimensions": ["query", "page"],
            "rowLimit": row_limit, "dataState": "final"}
    return _call(f"{API}/sites/{quote(site, safe='')}/searchAnalytics/query", token, body).get("rows", [])


def expected_ctr(position: float) -> float:
    """A rough organic click-through curve by position, used only to rank opportunities
    against each other. It is a convention, not a benchmark for any one site."""
    curve = {1: 0.28, 2: 0.15, 3: 0.10, 4: 0.07, 5: 0.05, 6: 0.04, 7: 0.03, 8: 0.025, 9: 0.02, 10: 0.018}
    return curve.get(max(1, round(position)), 0.01)


def analyse(rows: list, min_impressions: int = 50) -> dict:
    by_query, by_page = defaultdict(lambda: [0, 0, 0.0]), defaultdict(lambda: [0, 0, 0.0])
    pages_for_query = defaultdict(list)
    for r in rows:
        q, page = r["keys"][0], r["keys"][1] if len(r["keys"]) > 1 else ""
        for bucket, k in ((by_query, q), (by_page, page)):
            b = bucket[k]
            b[0] += r["clicks"]
            b[1] += r["impressions"]
            b[2] += r["position"] * r["impressions"]
        pages_for_query[q].append((page, r["impressions"], r["clicks"], r["position"]))

    def table(bucket, key):
        out = [{key: k, "clicks": c, "impressions": i, "ctr": round(c / i, 4) if i else 0, "position": round(p / i, 1) if i else 0}
               for k, (c, i, p) in bucket.items()]
        return sorted(out, key=lambda x: (-x["clicks"], -x["impressions"]))

    queries, pages = table(by_query, "query"), table(by_page, "page")
    # Positions 4-20 with real demand: the page already ranks; improving it moves fastest.
    striking = sorted((q for q in queries if 4 <= q["position"] <= 20 and q["impressions"] >= min_impressions),
                      key=lambda q: -q["impressions"])
    # On page one but earning far fewer clicks than its position usually does: title and description.
    low_ctr = sorted((dict(q, expected_ctr=expected_ctr(q["position"])) for q in queries
                      if q["position"] <= 10 and q["impressions"] >= min_impressions and q["ctr"] < 0.5 * expected_ctr(q["position"])),
                     key=lambda q: -q["impressions"])
    cannibal = []
    for q, entries in pages_for_query.items():
        real = [e for e in entries if e[1] >= max(10, min_impressions // 5)]
        if len(real) >= 2:
            total = sum(e[1] for e in real)
            if max(e[1] for e in real) / total < 0.8:
                cannibal.append({"query": q, "impressions": total,
                                 "pages": [{"page": e[0], "impressions": e[1], "clicks": e[2], "position": round(e[3], 1)}
                                           for e in sorted(real, key=lambda e: -e[1])]})
    cannibal.sort(key=lambda c: -c["impressions"])
    totals = {"clicks": sum(q["clicks"] for q in queries), "impressions": sum(q["impressions"] for q in queries)}
    return {"totals": totals, "queries": len(queries), "pages": len(pages), "top_queries": queries[:25], "top_pages": pages[:25],
            "striking_distance": striking[:25], "low_ctr": low_ctr[:25], "cannibalisation": cannibal[:25]}


def markdown(site: str, a: dict) -> str:
    out = [f"# Search Console: {site}", "", f"{a['totals']['clicks']} clicks, {a['totals']['impressions']} impressions, "
           f"{a['queries']} queries, {a['pages']} pages.", ""]

    def rows(title, items, cols, hint):
        nonlocal out
        out += [f"## {title} ({len(items)})", "", hint, ""]
        if items:
            out += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
            out += ["| " + " | ".join(str(i.get(c, "")) for c in cols) + " |" for i in items]
        out.append("")

    rows("Quick wins: positions 4-20", a["striking_distance"], ["query", "impressions", "clicks", "position"],
         "Already ranking with demand. Improve the page that ranks and link to it internally.")
    rows("Low click-through on page one", a["low_ctr"], ["query", "impressions", "ctr", "expected_ctr", "position"],
         "Seen but not clicked. Rewrite the title and description for these queries.")
    out += [f"## Cannibalisation ({len(a['cannibalisation'])})", "", "Several pages share one query. Pick one, merge, redirect.", ""]
    for c in a["cannibalisation"]:
        out.append(f"- **{c['query']}** ({c['impressions']} impressions): " + "; ".join(
            f"{p['page']} ({p['impressions']} imp, pos {p['position']})" for p in c["pages"]))
    rows("Top queries", a["top_queries"][:15], ["query", "clicks", "impressions", "ctr", "position"], "")
    rows("Top pages", a["top_pages"][:15], ["page", "clicks", "impressions", "ctr", "position"], "")
    return "\n".join(out) + "\n"


def main(args):
    token = os.environ.get("GSC_ACCESS_TOKEN", "")
    if args.action == "report":
        if args.rows:
            rows = json.loads(Path(args.rows).read_text(encoding="utf-8"))
            rows = rows.get("rows", rows) if isinstance(rows, dict) else rows
        else:
            if not token or not args.site:
                raise SystemExit("report needs a property (e.g. sc-domain:example.com) and GSC_ACCESS_TOKEN, or --rows FILE")
            rows = fetch_rows(args.site, token, args.days)
        a = analyse(rows)
        text = markdown(args.site or args.rows, a) if args.format == "md" else json.dumps(a, indent=2, ensure_ascii=False)
    elif args.action == "sites":
        if not token:
            raise SystemExit("sites needs GSC_ACCESS_TOKEN")
        text = json.dumps(_call(f"{API}/sites", token).get("siteEntry", []), indent=2)
    else:  # inspect
        if not token or not args.site or not args.url:
            raise SystemExit("inspect needs a property, one or more --url, and GSC_ACCESS_TOKEN")
        results = []
        for u in args.url[:50]:
            r = _call(INSPECT, token, {"inspectionUrl": u, "siteUrl": args.site}).get("inspectionResult", {})
            idx = r.get("indexStatusResult", {})
            results.append({"url": u, "verdict": idx.get("verdict"), "coverage": idx.get("coverageState"),
                            "google_canonical": idx.get("googleCanonical"), "user_canonical": idx.get("userCanonical"),
                            "last_crawl": idx.get("lastCrawlTime"), "robots": idx.get("robotsTxtState"),
                            "indexing": idx.get("indexingState")})
        text = json.dumps(results, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        print(text)
