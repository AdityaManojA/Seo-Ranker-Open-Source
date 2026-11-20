---
name: seo-pages
description: Build static, crawlable landing pages from a JSON spec - service pages, location pages, menu or catalogue topic pages, programmatic SEO - each with full head tags, schema graph, FAQ, NAP footer and varied cross-links, plus matching sitemap.xml, robots.txt and llms.txt. Use for "create landing pages", "service pages", "location pages", "programmatic SEO", "my React app has no crawlable content", "generate SEO pages".
---

# Page generator

For sites whose content lives in JavaScript or a database, pre-built HTML pages are the
most reliable way to give crawlers something to read. This generator writes them from one
spec file so pages, sitemap, robots.txt and llms.txt cannot drift apart.

## Spec

Start from `examples/pages.json`:

```json
{
  "business": { "...": "the profile from examples/business.json" },
  "disallow": ["/admin"],
  "facts": ["Address: ...", "Open every day, 7 am to 8 pm"],
  "anchors": { "from-slug": { "to-slug": "anchor text used on that page" } },
  "pages": [{
    "slug": "sourdough-bread-kochi", "crumb": "Sourdough bread", "anchor": "sourdough bread in Kochi",
    "title": "...", "description": "...", "h1": "...",
    "lead": "The direct answer, with the key fact.",
    "glance": ["Fact", "Fact"],
    "sections": [{ "h2": "...", "paragraphs": ["..."], "list": ["..."] }],
    "faq": [{ "q": "...", "a": "..." }]
  }]
}
```

## Build

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" pages spec.json --out public
```

Writes `public/<slug>/index.html` per page and `public/sitemap.xml`, `robots.txt`,
`llms.txt`. Each page has: title, description, canonical, robots, Open Graph and Twitter
tags; an `@graph` of `WebPage`, `WebSite`, the organisation node, `BreadcrumbList` and
`FAQPage`; a breadcrumb; the "At a glance" block; the body; cross-links to the other
pages; and a footer with name, address, tap-to-call phone and directions.

Wire it in before the site build so it runs on every deploy, for example in
`package.json`: `"prebuild": "python run.py pages spec.json --out public"`. Check that
existing `robots.txt`, `sitemap.xml` or `llms.txt` in the output folder are meant to be
replaced before the first run; the generator overwrites them.

## Quality gates

The build refuses a spec with any of these, and the same rules apply when writing one:

- Missing title, description, H1 or lead.
- Title outside 15-60 characters or description outside 70-160.
- Under 250 words of body copy.
- Two pages with the same title or description.

Beyond what the build checks:

- **Each page must be worth visiting on its own.** A location page needs things true only
  of that location: address, directions, landmarks, hours, staff, photos, local prices.
  Swapping a city name into one template makes doorway pages, which violate Google's spam
  policies.
- **Only real locations and real services.** No pages for towns the business does not
  serve.
- **Scale slowly.** Past about 30 templated pages, sample them by hand for sameness;
  `audit` reports `duplicate_content` above 80% overlap. If most of a page is shared
  boilerplate, write fewer, better pages.
- **Facts come from the business**: prices, timings, policies. Ask; never fill in.
  Where the data lives in a database, generate the spec from it at build time so prices in
  the copy cannot go stale.
- **No superlatives or health claims** the business cannot substantiate.

## Writing each page

- `lead`: answer the page's query in one or two sentences, with the main fact.
- `glance`: three to five confirmed facts a reader or an assistant can lift.
- `sections`: one question per H2, answer first.
- `faq`: real customer questions; answers repeat nothing false and stand alone.
- `anchors`: give each source page its own wording for each target so the same exact
  anchor does not repeat site-wide.

## Verify

Serve the output and audit it:

```
python -m http.server 8080 --directory public
python "${CLAUDE_PLUGIN_ROOT}/run.py" audit http://localhost:8080 --allow-private --local yes
```

`https` will fail on a plain local server; everything the generator controls should pass.
