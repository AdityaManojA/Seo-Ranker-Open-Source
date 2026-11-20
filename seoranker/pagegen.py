"""Build static, crawlable topic pages from a JSON spec.

Each page gets a full <head>, an @graph with WebPage + BreadcrumbList + the organisation
node (repeated on every page so no @id dangles), a visible NAP footer, FAQ markup that
mirrors visible questions, and cross-links whose anchor text differs per source page.
The same run writes sitemap.xml, robots.txt and llms.txt so all four stay in step.

Run it before your site build (for example as an npm "prebuild" script) and point the
output at the folder your host serves statically.
"""
from __future__ import annotations

from datetime import date
from html import escape as e
from pathlib import Path

from . import llmstxt, robots, schema, sitemap

CSS = """*{box-sizing:border-box}body{margin:0;font:17px/1.65 system-ui,-apple-system,"Segoe UI",sans-serif;color:#1c1c1a;background:#fbfaf7}
main,header,footer{max-width:760px;margin:0 auto;padding:0 20px}header{padding-top:20px}nav a{margin-right:14px}
h1{font-size:2rem;line-height:1.2;margin:.6em 0 .3em}h2{font-size:1.3rem;margin:1.8em 0 .4em}a{color:#1f4fd8}
.lead{font-size:1.12rem}.glance{background:#fff;border:1px solid #e3e1d9;border-radius:10px;padding:14px 18px;margin:20px 0}
.glance ul{margin:6px 0 0;padding-left:20px}.crumb{font-size:.9rem;color:#666}footer{margin-top:48px;padding:24px 20px 40px;border-top:1px solid #e3e1d9;font-size:.95rem}
@media(prefers-color-scheme:dark){body{background:#151514;color:#eceae3}.glance{background:#1f1f1d;border-color:#35352f}a{color:#8fb0ff}footer{border-color:#35352f}.crumb{color:#a5a39b}}"""


def _nap(biz: dict) -> str:
    a = biz.get("address") or {}
    line = ", ".join(str(x) for x in (a.get("street"), a.get("city"), a.get("region"), a.get("postal_code")) if x)
    parts = [f"<strong>{e(biz['name'])}</strong>"]
    if line:
        parts.append(e(line))
    if biz.get("phone"):
        tel = "".join(c for c in biz["phone"] if c.isdigit() or c == "+")
        parts.append(f'<a href="tel:{tel}">{e(biz["phone"])}</a>')
    if biz.get("map_url"):
        parts.append(f'<a href="{e(biz["map_url"])}">Directions</a>')
    return " &middot; ".join(parts)


def _body(page: dict) -> str:
    out = []
    for s in page.get("sections", []):
        out.append(f"<h2>{e(s['h2'])}</h2>")
        out += [f"<p>{e(p)}</p>" for p in s.get("paragraphs", [])]
        if s.get("list"):
            out.append("<ul>" + "".join(f"<li>{e(i)}</li>" for i in s["list"]) + "</ul>")
        if s.get("html"):
            out.append(s["html"])
    if page.get("faq"):
        out.append("<h2>Questions</h2>")
        out += [f"<h3>{e(f['q'])}</h3><p>{e(f['a'])}</p>" for f in page["faq"]]
    return "\n".join(out)


def render(page: dict, spec: dict, today: str) -> str:
    biz = spec["business"]
    site = biz["url"].rstrip("/")
    url = f"{site}/{page['slug']}/"
    lang = biz.get("language", "en")
    org = schema.organization_node(biz)
    anchors = spec.get("anchors", {}).get(page["slug"], {})
    related = [p for p in spec["pages"] if p["slug"] != page["slug"]]
    graph = schema.graph(
        {"@type": "WebPage", "@id": f"{url}#webpage", "url": url, "name": page["title"], "description": page["description"],
         "inLanguage": lang, "isPartOf": {"@id": f"{site}/#website"}, "about": {"@id": f"{site}/#organization"},
         "breadcrumb": {"@id": f"{url}#breadcrumb"}, "dateModified": today},
        schema.website_node(biz), org,
        schema.breadcrumb_node(url, [("Home", f"{site}/"), (page.get("crumb") or page["h1"], url)]),
        schema.faq_node(url, page["faq"]) if page.get("faq") else None)
    image = page.get("image") or biz.get("logo") or ""
    glance = ("<div class=\"glance\"><strong>At a glance</strong><ul>" + "".join(f"<li>{e(g)}</li>" for g in page["glance"]) + "</ul></div>") if page.get("glance") else ""
    more = ("<h2>More from " + e(biz["name"]) + "</h2><ul>" + "".join(
        f'<li><a href="/{e(p["slug"])}/">{e(anchors.get(p["slug"]) or p.get("anchor") or p["h1"])}</a></li>' for p in related) + "</ul>") if related else ""
    return f"""<!doctype html>
<html lang="{e(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(page['title'])}</title>
<meta name="description" content="{e(page['description'])}">
<link rel="canonical" href="{e(url)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(biz['name'])}">
<meta property="og:title" content="{e(page['title'])}">
<meta property="og:description" content="{e(page['description'])}">
<meta property="og:url" content="{e(url)}">
{f'<meta property="og:image" content="{e(image)}">' if image else ''}
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
{schema.script_tag(graph)}
</head>
<body>
<header><nav aria-label="Breadcrumb" class="crumb"><a href="/">Home</a> &rsaquo; {e(page.get('crumb') or page['h1'])}</nav></header>
<main>
<h1>{e(page['h1'])}</h1>
<p class="lead">{e(page['lead'])}</p>
{glance}
{_body(page)}
{more}
</main>
<footer><p>{_nap(biz)}</p><p>Updated <time datetime="{today}">{today}</time></p></footer>
</body>
</html>
"""


def check_spec(spec: dict) -> list:
    """Problems that would produce weak or duplicate pages. Build refuses on any of them."""
    problems, seen_t, seen_d = [], {}, {}
    for p in spec.get("pages", []):
        s = p.get("slug", "?")
        for field in ("slug", "title", "description", "h1", "lead"):
            if not p.get(field):
                problems.append(f"{s}: missing {field}")
        if not 15 <= len(p.get("title", "")) <= 60:
            problems.append(f"{s}: title is {len(p.get('title', ''))} characters (aim for 15-60)")
        if not 70 <= len(p.get("description", "")) <= 160:
            problems.append(f"{s}: description is {len(p.get('description', ''))} characters (aim for 70-160)")
        words = len(" ".join([p.get("lead", "")] + [" ".join(x.get("paragraphs", []) + x.get("list", [])) for x in p.get("sections", [])]
                             + [f["q"] + " " + f["a"] for f in p.get("faq", [])]).split())
        if words < 250:
            problems.append(f"{s}: only {words} words of body copy; a page this thin will not rank and may look like doorway content")
        for store, field in ((seen_t, "title"), (seen_d, "description")):
            v = p.get(field, "").strip().lower()
            if v and v in store:
                problems.append(f"{s}: same {field} as {store[v]}")
            store[v] = s
    return problems


def build(spec: dict, out_dir: str, force: bool = False) -> list:
    problems = check_spec(spec)
    if problems and not force:
        raise SystemExit("Spec has problems; fix them before building:\n- " + "\n- ".join(problems))
    biz = spec["business"]
    site = biz["url"].rstrip("/")
    today = date.today().isoformat()
    out = Path(out_dir)
    written = []
    for page in spec["pages"]:
        target = out / page["slug"] / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(page, spec, today), encoding="utf-8", newline="\n")
        written.append(str(target))
    urls = [f"{site}/"] + [f"{site}/{p['slug']}/" for p in spec["pages"]] + spec.get("extra_urls", [])
    files = {
        "sitemap.xml": sitemap.generate(urls, today),
        "robots.txt": robots.generate(f"{site}/sitemap.xml", spec.get("disallow", []), block_training=spec.get("block_ai_training", False)),
        "llms.txt": llmstxt.generate(biz["name"], biz.get("description", ""), {
            "Pages": [{"title": biz["name"], "url": f"{site}/", "desc": biz.get("description", "")}]
            + [{"title": p["title"], "url": f"{site}/{p['slug']}/", "desc": p["description"]} for p in spec["pages"]]},
            facts=spec.get("facts")),
    }
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
        written.append(str(out / name))
    return written
