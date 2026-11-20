---
name: seo-technical
description: Technical SEO - crawlability, indexability, canonicals, redirects, HTTPS and host consolidation, soft 404s, JavaScript rendering, robots.txt, sitemaps, security headers, URL structure, IndexNow. Use for "Google isn't indexing my pages", "canonical issue", "redirect chain", "SPA SEO", "crawl errors", "robots.txt", "sitemap".
---

# Technical SEO

Run `python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url> --out seo-out` and work through the
`technical` findings, or `page <url>` for a single URL.

## The checks and how to fix each

| Check | Why it matters | Fix |
|---|---|---|
| `https` | Mixed signals and browser warnings | 301 every http:// URL to https:// |
| `host_consolidation` | `www` and the bare domain are two sites to a crawler | 301 one to the other. Confirm the TLS certificate covers both names, or the redirect itself fails |
| `robots_txt` | A stray `Disallow: /` removes the site | Allow the site, disallow only private paths, add a `Sitemap:` line |
| `sitemap` | Discovery of new and deep pages | Only canonical, indexable, 200-status URLs on the live hostname. `lastmod` must be the real change date |
| `soft_404` | Missing URLs returning 200 waste crawl and create duplicates | Return 404. See single-page apps below |
| `canonical` | Tells engines which URL is the page | One absolute, self-referencing canonical per page, same host and scheme as the live URL |
| `indexable` | `noindex` removes a page | Keep it only on admin, cart, thank-you, internal search and policy pages |
| `ssr_content` | Most AI crawlers and some search crawlers do not run JavaScript | Server-render or pre-render |
| `redirect_chain` | Each hop loses time and sometimes signals | Point links and redirects at the final URL |
| `security_headers` | Trust and safety | HSTS, `X-Content-Type-Options: nosniff`, a CSP, `Referrer-Policy` |
| `charset`, `viewport`, `lang` | Correct text, mobile layout, language targeting | Declare all three in `<head>` |

## Single-page apps (React, Vue, Vite)

These patterns come up again and again:

- **A catch-all rewrite to `index.html` creates soft 404s** and makes every unknown URL a
  copy of the home page. Rewrite only the routes that exist; let everything else 404.
- **Give each indexable route its own HTML file** with its own title, description and
  canonical. A route that shares the home page's HTML gets indexed under the home title.
- **Put real content in the HTML.** Pre-render the page's text, headings, links and
  structured data at build time; the app can take over when it loads. Content that only
  appears after JavaScript runs is invisible to crawlers that do not execute it.
- **Do not hide pre-rendered text from users.** Text in the HTML should be the same text
  users see once the app renders. Hidden blocks that differ from the visible page are
  cloaking.
- **Secondary hostnames** from the host (`*.web.app`, `*.pages.dev`, `*.vercel.app`) serve
  a duplicate site. Redirect them to the real domain or canonicalise.
- **Policy pages** (`/privacy`, `/terms`) need their own canonical; `noindex, follow` and
  leaving them out of the sitemap is a reasonable choice.
- **Admin routes:** `noindex, nofollow` plus `Disallow` in robots.txt and no public links.

## Rendering

`python "${CLAUDE_PLUGIN_ROOT}/run.py" render <url>` compares the server's HTML with what a
local Chrome or Edge renders. `audit --render` does this for several pages as the
`render_parity` check. It fails when crawlers get much less than visitors, and warns in
the other direction: a pre-rendered block far longer than the rendered page means
crawlers are served text people never see.

React 19 and Next.js stream `<title>` and meta tags into the body; the parser reads them
there, as browsers and Google do.

## Generators

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" robots --generate --sitemap https://site/sitemap.xml --disallow /admin
python "${CLAUDE_PLUGIN_ROOT}/run.py" sitemap --generate urls.txt
python "${CLAUDE_PLUGIN_ROOT}/run.py" indexnow --host site.com --key <key> --urls changed.txt
```

IndexNow reaches Bing, Yandex and others, not Google. The key file must be live at
`https://<host>/<key>.txt` first. The command is a dry run until `--send` is added; ask
the user before sending.

## Confirm indexing

The tool cannot see Google's index. Ask the user to use URL Inspection in Search Console
for the pages that matter, and to read the "Why pages aren't indexed" table. "Crawled -
currently not indexed" is usually a content-quality signal, not a technical one.
