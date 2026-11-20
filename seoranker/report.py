"""Render an audit result as Markdown or a self-contained HTML page."""
from __future__ import annotations

from html import escape

ICON = {"pass": "PASS", "warn": "WARN", "fail": "FAIL", "na": "N/A"}


def priority(f: dict) -> str:
    if f["status"] not in ("warn", "fail"):
        return ""
    return "Critical" if f["impact"] >= 3 else "High" if f["impact"] >= 1.5 else "Medium" if f["impact"] >= 0.5 else "Low"


def markdown(a: dict) -> str:
    out = [f"# SEO audit: {a['url']}", "",
           f"**Score {a['score']}/100 (grade {a['grade']})** from {a['pages_audited']} page(s), {a['audited_at']}.", ""]
    if a["unmeasured"]:
        out += [f"Not measured, and left out of the score: {', '.join(a['unmeasured'])}.", ""]
    out += ["| Category | Score | Weight | Checks |", "|---|---:|---:|---:|"]
    out += [f"| {c['name']} | {c['score']} | {c['weight']} | {c['checks']} |" for c in a["categories"].values()]
    todo = [f for f in a["findings"] if f["status"] in ("warn", "fail")]
    out += ["", f"## What to fix ({len(todo)})", ""]
    for i, f in enumerate(todo, 1):
        out += [f"### {i}. {f['title']}", f"- Priority: **{priority(f)}** ({f['category']}, costs {f['impact']} points)",
                f"- Found: {f['evidence']}", f"- Fix: {f['fix']}"]
        if f["urls"]:
            out.append("- Pages: " + ", ".join(f["urls"][:8]) + (f" and {len(f['urls']) - 8} more" if len(f["urls"]) > 8 else ""))
        out.append("")
    passed = [f for f in a["findings"] if f["status"] == "pass"]
    out += [f"## Passing ({len(passed)})", ""] + [f"- {f['title']}" + (f": {f['evidence']}" if f["evidence"] else "") for f in passed]
    if a["ai_crawlers"]:
        out += ["", "## AI crawler access", "", "| Bot | Operator | Purpose | Access | Named in robots.txt |", "|---|---|---|---|---|"]
        out += [f"| {c['token']} | {c['owner']} | {c['purpose']} | {'allowed' if c['allowed'] else 'BLOCKED'} | {'yes' if c['explicit'] else 'no'} |" for c in a["ai_crawlers"]]
    notes = a.get("notes", {})
    if notes.get("retired_schema"):
        out += ["", "## Structured data notes", ""] + [f"- {t}: {n}" for t, n in notes["retired_schema"].items()]
    if notes.get("schema_recommended"):
        out += ["", "Recommended properties not yet set:"] + [f"- {t}: {', '.join(p)}" for t, p in notes["schema_recommended"].items()]
    out += ["", "## Pages", "", "| URL | Status | Words | Title |", "|---|---:|---:|---|"]
    out += [f"| {p['url']} | {p['status']} | {p['words']} | {p['title'][:70].replace('|', '/')} |" for p in a["pages"]]
    return "\n".join(out) + "\n"


CSS = """
:root{--bg:#f7f7f5;--card:#fff;--ink:#1a1a18;--mute:#66665f;--line:#e2e2dc;--pass:#1a7f4b;--warn:#a86400;--fail:#c0392b;--na:#77776f;--accent:#1f4fd8}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--card:#1e1e1c;--ink:#ecece6;--mute:#a3a39a;--line:#33332f;--pass:#4cc38a;--warn:#e0a13a;--fail:#f0685a;--na:#8f8f86;--accent:#8fb0ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:980px;margin:0 auto;padding:32px 16px 64px}h1{font-size:1.5rem;margin:0 0 4px;overflow-wrap:anywhere}h2{font-size:1.15rem;margin:36px 0 12px}
.mute{color:var(--mute)}.top{display:flex;gap:24px;align-items:center;flex-wrap:wrap;margin:24px 0}
.score{font-size:3.4rem;font-weight:700;line-height:1;font-variant-numeric:tabular-nums}.score small{font-size:1rem;color:var(--mute);font-weight:400}
.cats{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}
.cat,.f{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.cat b{font-size:1.5rem;font-variant-numeric:tabular-nums}.bar{height:6px;background:var(--line);border-radius:3px;margin-top:8px;overflow:hidden}.bar i{display:block;height:100%}
.f{margin-bottom:10px}.f h3{font-size:1rem;margin:0 0 6px}.tag{display:inline-block;font-size:.72rem;font-weight:700;letter-spacing:.04em;padding:2px 7px;border-radius:4px;margin-right:8px;color:#fff}
.fail{background:var(--fail)}.warn{background:var(--warn)}.pass{background:var(--pass)}.na{background:var(--na)}
.f p{margin:4px 0;overflow-wrap:anywhere}.f details{margin-top:6px}.f li{overflow-wrap:anywhere}
.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.92rem}th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
a{color:var(--accent)}ul.ok{columns:2;padding-left:18px}@media(max-width:640px){ul.ok{columns:1}}
"""


def _colour(score: int) -> str:
    return "var(--pass)" if score >= 80 else "var(--warn)" if score >= 55 else "var(--fail)"


def html(a: dict) -> str:
    e = escape
    todo = [f for f in a["findings"] if f["status"] in ("warn", "fail")]
    passed = [f for f in a["findings"] if f["status"] == "pass"]
    parts = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
             f"<meta name='robots' content='noindex'><title>SEO audit: {e(a['url'])}</title><style>{CSS}</style></head><body><main>",
             f"<h1>SEO audit: {e(a['url'])}</h1><div class='mute'>{a['pages_audited']} page(s) audited, {e(a['audited_at'])}, seo-ranker {e(a['version'])}</div>",
             f"<div class='top'><div class='score' style='color:{_colour(a['score'])}'>{a['score']}<small>/100, grade {a['grade']}</small></div>"
             f"<div class='mute'>{len(todo)} thing(s) to fix, {len(passed)} passing."
             + (f"<br>Not measured and left out of the score: {e(', '.join(a['unmeasured']))}." if a["unmeasured"] else "") + "</div></div>",
             "<div class='cats'>"]
    for c in a["categories"].values():
        parts.append(f"<div class='cat'><div class='mute'>{e(c['name'])}</div><b>{c['score']}</b> <span class='mute'>weight {c['weight']}</span>"
                     f"<div class='bar'><i style='width:{c['score']}%;background:{_colour(c['score'])}'></i></div></div>")
    parts.append(f"</div><h2>What to fix, biggest gain first ({len(todo)})</h2>")
    for f in todo:
        urls = ("<details><summary>" + f"{len(f['urls'])} page(s)</summary><ul>" + "".join(f"<li>{e(u)}</li>" for u in f["urls"]) + "</ul></details>") if f["urls"] else ""
        parts.append(f"<div class='f'><h3><span class='tag {f['status']}'>{ICON[f['status']]}</span>{e(f['title'])}</h3>"
                     f"<p class='mute'>{e(priority(f))} priority, {e(f['category'])}, costs {f['impact']} points</p>"
                     f"<p><b>Found:</b> {e(str(f['evidence']))}</p><p><b>Fix:</b> {e(f['fix'])}</p>{urls}</div>")
    parts.append(f"<h2>Passing ({len(passed)})</h2><ul class='ok'>" + "".join(f"<li>{e(f['title'])}</li>" for f in passed) + "</ul>")
    if a["ai_crawlers"]:
        parts.append("<h2>AI crawler access</h2><div class='wrap'><table><tr><th>Bot</th><th>Operator</th><th>Purpose</th><th>Access</th></tr>"
                     + "".join(f"<tr><td>{e(c['token'])}</td><td>{e(c['owner'])}</td><td>{e(c['purpose'])}</td>"
                               f"<td><span class='tag {'pass' if c['allowed'] else 'fail'}'>{'ALLOWED' if c['allowed'] else 'BLOCKED'}</span></td></tr>" for c in a["ai_crawlers"])
                     + "</table></div>")
    parts.append("<h2>Pages</h2><div class='wrap'><table><tr><th>URL</th><th class='n'>Status</th><th class='n'>Words</th><th>Title</th><th>Failing checks</th></tr>"
                 + "".join(f"<tr><td>{e(p['url'])}</td><td class='n'>{p['status']}</td><td class='n'>{p['words']}</td><td>{e(p['title'][:80])}</td><td>{e(', '.join(p['fails']))}</td></tr>" for p in a["pages"])
                 + "</table></div></main></body></html>")
    return "".join(parts)
