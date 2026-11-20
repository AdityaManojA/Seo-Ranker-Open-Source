"""Score history from a folder of audit.json files (any depth), oldest first."""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

from .checks import CATEGORY_NAMES


def collect(folder: str) -> dict:
    runs = []
    for f in Path(folder).rglob("audit.json"):
        try:
            a = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if a.get("tool") != "seo-ranker":
            continue
        runs.append({"file": str(f), "at": a["audited_at"], "url": a["url"], "score": a["score"], "pages": a["pages_audited"],
                     "scoring_version": a.get("scoring_version"), "categories": {k: v["score"] for k, v in a["categories"].items()},
                     "failing": sum(1 for x in a["findings"] if x["status"] == "fail")})
    runs.sort(key=lambda r: r["at"])
    versions = {r["scoring_version"] for r in runs}
    return {"runs": runs, "mixed_versions": len(versions) > 1, "sites": sorted({r["url"] for r in runs})}


def markdown(t: dict) -> str:
    if not t["runs"]:
        return "No seo-ranker audit.json files found.\n"
    cats = sorted({c for r in t["runs"] for c in r["categories"]}, key=list(CATEGORY_NAMES).index)
    out = ["# Score history", ""]
    if len(t["sites"]) > 1:
        out += [f"Several sites in this folder: {', '.join(t['sites'])}. Compare runs of one site only.", ""]
    if t["mixed_versions"]:
        out += ["Scoring changed between some of these runs; scores across versions are not comparable.", ""]
    out += ["| Date | Score | Failing | " + " | ".join(CATEGORY_NAMES[c] for c in cats) + " |", "|---" * (3 + len(cats)) + "|"]
    for r in t["runs"]:
        out.append(f"| {r['at'][:10]} | {r['score']} | {r['failing']} | " + " | ".join(str(r["categories"].get(c, "-")) for c in cats) + " |")
    first, last = t["runs"][0], t["runs"][-1]
    out += ["", f"Change since {first['at'][:10]}: {last['score'] - first['score']:+d} points."]
    return "\n".join(out) + "\n"


def html(t: dict) -> str:
    runs = t["runs"]
    w, h, pad = 720, 260, 36
    pts = ""
    if len(runs) >= 2:
        xs = [pad + i * (w - 2 * pad) / (len(runs) - 1) for i in range(len(runs))]
        ys = [h - pad - r["score"] / 100 * (h - 2 * pad) for r in runs]
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
        dots = "".join(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='4'><title>{escape(r['at'][:10])}: {r['score']}</title></circle>"
                       f"<text x='{x:.1f}' y='{y - 10:.1f}' text-anchor='middle'>{r['score']}</text>" for x, y, r in zip(xs, ys, runs))
        labels = "".join(f"<text x='{x:.1f}' y='{h - 10}' text-anchor='middle' class='m'>{escape(r['at'][5:10])}</text>" for x, r in zip(xs, runs))
        grid = "".join(f"<line x1='{pad}' x2='{w - pad}' y1='{h - pad - v / 100 * (h - 2 * pad):.1f}' y2='{h - pad - v / 100 * (h - 2 * pad):.1f}' class='g'/>"
                       f"<text x='{pad - 6}' y='{h - pad - v / 100 * (h - 2 * pad) + 4:.1f}' text-anchor='end' class='m'>{v}</text>" for v in (0, 50, 100))
        pts = (f"<svg viewBox='0 0 {w} {h}' role='img' aria-label='Score over time'>{grid}"
               f"<polyline points='{line}' fill='none' class='l'/>{dots}{labels}</svg>")
    body = escape(markdown(t)).replace("\n", "<br>")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Score history</title><style>
:root{{--bg:#f7f7f5;--ink:#1a1a18;--mute:#66665f;--line:#e2e2dc;--accent:#1f4fd8}}
@media(prefers-color-scheme:dark){{:root{{--bg:#141413;--ink:#ecece6;--mute:#a3a39a;--line:#33332f;--accent:#8fb0ff}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}}main{{max-width:900px;margin:0 auto;padding:28px 16px}}
svg{{width:100%;height:auto}}svg text{{fill:var(--ink);font-size:12px}}.m{{fill:var(--mute)}}.g{{stroke:var(--line)}}
.l{{stroke:var(--accent);stroke-width:2.5}}circle{{fill:var(--accent)}}.t{{overflow-x:auto;font-family:ui-monospace,monospace;font-size:13px;white-space:nowrap}}
</style></head><body><main><h1>Score history</h1>{pts or '<p>Two or more audits are needed for a chart.</p>'}<div class="t">{body}</div></main></body></html>"""
