"""Turn an audit into the files and config snippets that fix it.

Nothing on the site is changed. The command writes a folder of ready-to-apply files and a
FIXES.md that says, for each finding, which file to use and where it goes. Only facts the
audit observed (or a business profile supplied) are used: a missing meta description is
marked TODO for a person to write, never invented.
"""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from . import llmstxt, robots, schema, sitemap

STACKS = ("firebase", "netlify", "vercel", "nginx", "apache", "cloudflare")
SECURITY = {
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": "upgrade-insecure-requests",
}
NOT_FOUND_PAGE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, follow">
<title>Page not found | {name}</title>
</head>
<body>
<main>
<h1>Page not found</h1>
<p>There is no page at this address. It may have moved, or the link may be mistyped.</p>
<p><a href="/">Go to the home page</a></p>
</main>
</body>
</html>
"""


def _slug(url: str) -> str:
    path = urlsplit(url).path.strip("/")
    return re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-") or "home"


def _status(audit: dict) -> dict:
    return {f["id"]: f for f in audit["findings"]}


def head_snippet(page: dict, site_name: str, missing: set) -> str:
    """The <head> tags a page lacks, built only from what the audit saw on it."""
    url, title = page["url"], page["title"] or page["h1"]
    lines = []
    if "charset" in missing:
        lines.append('<meta charset="utf-8">')
    if "viewport" in missing:
        lines.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    if "canonical" in missing:
        lines.append(f'<link rel="canonical" href="{escape(url)}">')
    if "meta_description" in missing and not page.get("description"):
        lines.append('<!-- TODO: write a 70-160 character description of this page -->\n<meta name="description" content="">')
    if "open_graph" in missing:
        desc = page.get("description") or ""
        lines += ['<meta property="og:type" content="website">',
                  f'<meta property="og:site_name" content="{escape(site_name)}">',
                  f'<meta property="og:title" content="{escape(title)}">',
                  f'<meta property="og:url" content="{escape(url)}">']
        lines.append(f'<meta property="og:description" content="{escape(desc)}">' if desc else
                     '<!-- TODO: og:description, same text as the meta description -->')
        lines.append('<!-- TODO: og:image, an absolute URL to a 1200x630 image -->')
    if "twitter_card" in missing:
        lines.append('<meta name="twitter:card" content="summary_large_image">')
    if not lines:
        return ""
    lang = '<!-- also set the language on the html element, e.g. <html lang="en"> -->\n' if "lang" in missing else ""
    return f"<!-- {url} -->\n{lang}" + "\n".join(lines) + "\n"


def hosting(stack: str, host: str, alt_host: str, needs: set) -> tuple[str, str]:
    """(filename, content) for the hosting config that sets headers, real 404s and the
    www/apex redirect. Only the parts the audit found missing are included."""
    hdrs = SECURITY if "security_headers" in needs else {}
    redirect = alt_host if "host_consolidation" in needs else ""
    if stack == "firebase":
        cfg = {"hosting": {"public": "dist", "cleanUrls": True}}
        if hdrs:
            cfg["hosting"]["headers"] = [{"source": "**", "headers": [{"key": k, "value": v} for k, v in hdrs.items()]}]
        note = []
        if "soft_404" in needs:
            note.append("Remove any rewrite of \"**\" to \"/index.html\" and put 404.html in the public folder.")
        if redirect:
            note.append(f"Firebase cannot redirect between domains in firebase.json: connect {redirect} in the Hosting console and choose 'Redirect to {host}'.")
        text = json.dumps(cfg, indent=2)
        return "firebase.json.snippet", text + ("\n\n// " + "\n// ".join(note) if note else "") + "\n"
    if stack == "netlify":
        out = []
        if hdrs:
            out.append("# _headers\n/*\n" + "".join(f"  {k}: {v}\n" for k, v in hdrs.items()))
        if redirect:
            out.append(f"# _redirects\nhttps://{redirect}/* https://{host}/:splat 301!\n")
        if "soft_404" in needs:
            out.append("# Remove any '/* /index.html 200' rule from _redirects and add a 404.html to the publish folder.\n")
        return "netlify.snippet", "\n".join(out)
    if stack == "vercel":
        cfg = {}
        if hdrs:
            cfg["headers"] = [{"source": "/(.*)", "headers": [{"key": k, "value": v} for k, v in hdrs.items()]}]
        if redirect:
            cfg["redirects"] = [{"source": "/:path*", "has": [{"type": "host", "value": redirect}],
                                 "destination": f"https://{host}/:path*", "permanent": True}]
        text = json.dumps(cfg, indent=2) + "\n"
        if "soft_404" in needs:
            text += "\n// Remove any rewrite of \"/(.*)\" to \"/index.html\" and add a 404.html (or app/not-found for Next.js).\n"
        return "vercel.json.snippet", text
    if stack == "nginx":
        out = []
        if redirect:
            out.append(f"server {{\n    listen 443 ssl;\n    server_name {redirect};\n    return 301 https://{host}$request_uri;\n}}\n")
        inner = "".join(f'    add_header {k} "{v}" always;\n' for k, v in hdrs.items())
        if "soft_404" in needs:
            inner += "    # replace 'try_files $uri /index.html;' with:\n    try_files $uri $uri/ $uri.html =404;\n    error_page 404 /404.html;\n"
        if inner:
            out.append(f"# inside the server block for {host}\n" + inner)
        return "nginx.conf.snippet", "\n".join(out)
    if stack == "apache":
        out = []
        if redirect:
            out.append(f"RewriteEngine On\nRewriteCond %{{HTTP_HOST}} ^{re.escape(redirect)}$ [NC]\nRewriteRule ^(.*)$ https://{host}/$1 [L,R=301]\n")
        if hdrs:
            out.append("<IfModule mod_headers.c>\n" + "".join(f'  Header always set {k} "{v}"\n' for k, v in hdrs.items()) + "</IfModule>\n")
        if "soft_404" in needs:
            out.append("ErrorDocument 404 /404.html\n# and remove any FallbackResource /index.html\n")
        return ".htaccess.snippet", "\n".join(out)
    if stack == "cloudflare":
        out = []
        if hdrs:
            out.append("# _headers (Cloudflare Pages)\n/*\n" + "".join(f"  {k}: {v}\n" for k, v in hdrs.items()))
        if redirect:
            out.append(f"# Rules > Redirect Rules: when hostname equals {redirect}, 301 to https://{host} keeping the path.\n")
        if "soft_404" in needs:
            out.append("# Pages serves 404.html when it exists; a single-page app setting without one turns every URL into a 200.\n")
        return "cloudflare.snippet", "\n".join(out)
    raise ValueError(f"unknown stack {stack!r}; choose from {', '.join(STACKS)}")


def build(audit: dict, out_dir: str, stack: str = "", business: dict | None = None) -> list:
    st = _status(audit)
    bad = {k for k, f in st.items() if f["status"] in ("fail", "warn")}
    site = audit["url"].rstrip("/")
    host = urlsplit(audit["url"]).netloc
    alt = host[4:] if host.startswith("www.") else "www." + host
    home = audit["pages"][0] if audit["pages"] else {"title": host, "h1": "", "lang": "en"}
    site_name = (business or {}).get("name") or (home["title"].split("|")[-1].split(" - ")[-1].strip() or host)
    good_pages = [p for p in audit["pages"] if p["status"] == 200 and not p.get("noindex")]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    notes, written = [], []

    def write(name: str, text: str, why: str, where: str):
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(text, encoding="utf-8", newline="\n")
        written.append(name)
        notes.append(f"### {name}\n\n- Fixes: {why}\n- Put it: {where}\n")

    if bad & {"robots_txt", "ai_search_bots"}:
        write("robots.txt", robots.generate(f"{site}/sitemap.xml"),
              ", ".join(sorted(bad & {"robots_txt", "ai_search_bots"})),
              "at the site root (/robots.txt). Add Disallow lines for private paths before publishing.")
    if "sitemap" in bad or "orphan_pages" in bad:
        write("sitemap.xml", sitemap.generate([p["url"] for p in good_pages]), "sitemap",
              "at the site root (/sitemap.xml), then submit it in Search Console and Bing Webmaster Tools. "
              "It lists only the pages this audit crawled: add any others.")
    if "llms_txt" in bad:
        summary = home.get("description", "")
        entries = [{"title": p["title"] or p["h1"] or p["url"], "url": p["url"], "desc": p.get("description", "")} for p in good_pages]
        write("llms.txt", llmstxt.generate(site_name, summary, {"Pages": entries}), "llms_txt",
              "at the site root (/llms.txt). Read it through: every fact must match the pages.")
    if "soft_404" in bad:
        write("404.html", NOT_FOUND_PAGE.format(lang=escape(home.get("lang") or "en"), name=escape(site_name)), "soft_404",
              "in the folder your host publishes, alongside the hosting change below that stops unknown URLs returning 200.")
    if business and bad & {"entity_node", "jsonld_present", "local_schema", "schema_required"}:
        write("schema.html", schema.script_tag(schema.graph(schema.website_node(business), schema.organization_node(business))) + "\n",
              "structured data", "in the <head> of the home page, in the HTML itself.")
    elif bad & {"entity_node", "local_schema"}:
        notes.append("### Structured data\n\n- Fixes: entity_node / local_schema\n- Run again with `--business business.json` "
                     "(see examples/business.json) to generate it from confirmed facts.\n")

    head_ids = {"charset", "viewport", "canonical", "meta_description", "open_graph", "twitter_card", "lang"}
    heads = []
    for p in audit["pages"]:
        missing = (set(p.get("fails", [])) | set(p.get("warns", []))) & head_ids
        if p["status"] == 200 and missing:
            snippet = head_snippet(p, site_name, missing)
            if snippet:
                heads.append(snippet)
    if heads:
        write("head-tags.html", "\n".join(heads), "missing head tags on " + str(len(heads)) + " page(s)",
              "in each page's <head>, or in the template or build step that writes it. TODO lines need a person.")

    host_needs = bad & {"security_headers", "soft_404", "host_consolidation"}
    if host_needs:
        stacks = [stack] if stack else list(STACKS)
        for s in stacks:
            name, text = hosting(s, host, alt, host_needs)
            if text.strip():
                write(f"hosting/{name}", text, ", ".join(sorted(host_needs)), f"merged into your {s} configuration")

    manual = [f for f in audit["findings"] if f["status"] in ("fail", "warn") and f["id"] not in
              {"robots_txt", "ai_search_bots", "sitemap", "orphan_pages", "llms_txt", "soft_404", "security_headers",
               "host_consolidation", *head_ids}]
    text = [f"# Fixes for {audit['url']}", "",
            f"Generated from the audit of {audit['audited_at']} (score {audit['score']}). Nothing on the site was changed.", ""]
    text += ["## Files written", ""] + (notes or ["None: no finding has a generated fix."]) + [""]
    if manual:
        text += ["## Needs a person", ""] + [f"- **{f['title']}** ({f['id']}): {f['evidence']}. {f['fix']}" for f in manual]
    text += ["", "Re-run the audit after applying, and compare with `seo-ranker drift compare`."]
    (out / "FIXES.md").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    return ["FIXES.md"] + written
