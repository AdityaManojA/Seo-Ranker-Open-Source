---
name: seo-audit
description: Full SEO audit of a website with a reproducible score and a prioritised fix list covering technical, on-page, content, structured data, AI search, performance, links, images, social previews and local SEO. Use for "audit my site", "SEO check", "site health", "why isn't my site ranking", or before and after a launch.
---

# SEO audit

## Run it

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url> --max-pages 25 --out seo-out
```

- `--max-pages`: 25 suits a small business site. Use 100-300 for larger sites; the crawl
  waits `--delay` seconds (default 0.5) between requests and obeys robots.txt.
- `--psi`: also ask PageSpeed Insights for Core Web Vitals. Without it performance is
  judged on what the HTML shows and its weight is cut to match.
- `--local yes`: force local SEO checks for a business with a physical location whose
  schema is missing. `--local no` turns them off.
- `--allow-private`: for `localhost` and staging on a private address.
- `--render`: also render up to `--render-pages` pages in the user's Chrome or Edge and
  compare with the raw HTML, both ways: content crawlers miss, and pre-rendered text
  visitors never see.
- `--mirror URL`: another hostname serving the same build (a second Firebase, Netlify or
  Vercel site). It must redirect or canonicalise to the main host.
- `--fail-under 80`: non-zero exit below a score, for CI.

Then read `seo-out/audit.json`. Do not re-derive the score yourself.

## Read the result

- `score`, `grade`, `categories`: each category score is the weighted share of its checks
  that passed. A category's weight shrinks in proportion to the checks that could not be
  measured, so missing data never counts as a failure or a pass.
- `findings`: one per check, sorted by `impact` (points of the overall score it costs).
  `status` is `pass`, `warn`, `fail` or `na`. `evidence` is what was found; `urls` lists
  the affected pages.
- `unmeasured`: say these out loud in the report.
- `ai_crawlers`: per-bot access from robots.txt.
- `notes`: retired rich-result types in use and recommended schema properties not set.
- `pages`: per-page status, word count, title and failing checks.

## What the tool cannot see - check by hand

Do these and add them to the report; they are judgement calls a script should not make:

1. **Does each page answer its query?** Open the top three pages. Is the answer in the
   first screen? Would a customer trust it? Is anything stated that cannot be true?
2. **Search Console**, if the user has access: indexed vs submitted pages, the "Why pages
   aren't indexed" reasons, top queries with high impressions and low click-through, manual
   actions.
3. **Brand search:** search the brand name. Is the right site first? Is there a knowledge
   panel or business profile, and is it correct?
4. **Rendering:** if `ssr_content` failed or warned, the content depends on JavaScript.
   Confirm by viewing the page source, not the inspector.
5. **Local businesses:** the Google Business Profile itself (see `seo-local`). On-site
   checks cover a small part of local ranking.

## Write the report

Lead with the score and the one-sentence reason for it. Then:

1. **Fix first** - findings that stop pages being crawled, indexed or trusted
   (`status_ok`, `indexable`, `robots_txt`, `https`, `soft_404`, `ssr_content`,
   `ai_search_bots`, broken links).
2. **Fix next** - the rest in `impact` order. For each: what was found, on which pages,
   the exact change, and how to confirm it (the command to re-run).
3. **Not measured** - what needs the user's own data.
4. **Already good** - short, so the user knows what not to touch.

Keep the tool's wording for evidence and do not round findings up into something more
alarming. A site scoring 85 is in good shape; say so.

## Turn findings into files

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" fix seo-out/audit.json --stack firebase --out seo-fixes [--business business.json]
```

Writes `FIXES.md` plus ready-to-apply files: robots.txt, sitemap.xml, llms.txt, 404.html,
missing head tags per page, and the hosting snippet for headers, real 404s and the
www/apex redirect. Missing descriptions and images are left as TODO. Review the files
with the user, then apply them in their codebase when asked.

## After fixes

Re-run with the same options and compare:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" drift compare before/audit.json after/audit.json
```
