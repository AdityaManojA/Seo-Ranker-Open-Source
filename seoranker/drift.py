"""Compare two audit.json files: what regressed, what improved, what changed on pages."""
from __future__ import annotations

ORDER = {"pass": 2, "warn": 1, "fail": 0}


def compare(before: dict, after: dict) -> dict:
    b = {f["id"]: f for f in before["findings"]}
    regressions, improvements = [], []
    for f in after["findings"]:
        o = b.get(f["id"])
        if not o or not (o["measured"] and f["measured"]):
            continue
        row = {"id": f["id"], "title": f["title"], "before": o["status"], "after": f["status"], "evidence": f["evidence"]}
        if ORDER[f["status"]] < ORDER[o["status"]] or f["earned"] < o["earned"] - 0.05:
            regressions.append(row)
        elif ORDER[f["status"]] > ORDER[o["status"]] or f["earned"] > o["earned"] + 0.05:
            improvements.append(row)
    bp, ap = {p["url"]: p for p in before["pages"]}, {p["url"]: p for p in after["pages"]}
    changed = []
    for url in sorted(set(bp) & set(ap)):
        diffs = {k: [bp[url][k], ap[url][k]] for k in ("status", "title", "h1") if bp[url][k] != ap[url][k]}
        if bp[url]["words"] and abs(ap[url]["words"] - bp[url]["words"]) / bp[url]["words"] > 0.25:
            diffs["words"] = [bp[url]["words"], ap[url]["words"]]
        if diffs:
            changed.append({"url": url, **diffs})
    return {"before": {"score": before["score"], "at": before["audited_at"]}, "after": {"score": after["score"], "at": after["audited_at"]},
            "score_change": after["score"] - before["score"],
            "categories": {k: after["categories"][k]["score"] - before["categories"][k]["score"]
                           for k in after["categories"] if k in before["categories"] and after["categories"][k]["score"] != before["categories"][k]["score"]},
            "regressions": regressions, "improvements": improvements, "pages_changed": changed,
            "pages_removed": sorted(set(bp) - set(ap)), "pages_added": sorted(set(ap) - set(bp))}


def markdown(d: dict) -> str:
    out = [f"# SEO drift: {d['before']['score']} -> {d['after']['score']} ({d['score_change']:+d})", "",
           f"Compared {d['before']['at']} with {d['after']['at']}.", ""]
    for name, rows in (("Regressions", d["regressions"]), ("Improvements", d["improvements"])):
        out += [f"## {name} ({len(rows)})", ""] + [f"- {r['title']}: {r['before']} -> {r['after']}. {r['evidence']}" for r in rows] + [""]
    if d["pages_changed"]:
        out += ["## Pages that changed", ""] + ["- " + p["url"] + ": " + ", ".join(f"{k} {v[0]!r} -> {v[1]!r}" for k, v in p.items() if k != "url") for p in d["pages_changed"]] + [""]
    for name, rows in (("Pages no longer found", d["pages_removed"]), ("New pages", d["pages_added"])):
        if rows:
            out += [f"## {name}", ""] + [f"- {u}" for u in rows] + [""]
    return "\n".join(out)
