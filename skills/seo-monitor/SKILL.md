---
name: seo-monitor
description: Ongoing SEO monitoring and reporting - scheduled audits, regression detection between deploys, CI gates, server log analysis of search and AI crawlers, monthly reports from Search Console and business profile data. Use for "monitor my SEO", "SEO report", "did the deploy break anything", "track rankings", "which bots crawl my site", "monthly report".
---

# Monitoring

## Catch regressions

Keep each audit and compare the newest with the previous one:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url> --out seo-out/2026-11-20
python "${CLAUDE_PLUGIN_ROOT}/run.py" drift compare seo-out/2026-10-20/audit.json seo-out/2026-11-20/audit.json
```

`drift` lists checks that got worse, checks that improved, pages whose title, H1, status
or word count changed, and pages that appeared or vanished. Use the same `--max-pages`
each time or the comparison is skewed.

**In CI**, against a preview deployment:

```
python run.py audit https://preview.example.com --max-pages 30 --fail-under 80 --quiet --format json > audit.json
python run.py drift compare baseline.json audit.json --fail-on-regression
```

The checks that most deserve a hard gate are the ones that remove a site from search:
`indexable`, `robots_txt`, `canonical`, `status_ok`, `soft_404`.

## Score history

Keep every audit in dated folders and chart them:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" trend seo-out --format html --out seo-out/trend.html
```

## Search Console

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" gsc report sc-domain:example.com --days 28
python "${CLAUDE_PLUGIN_ROOT}/run.py" gsc inspect sc-domain:example.com --url https://example.com/page
```

Needs `GSC_ACCESS_TOKEN` (an OAuth token with the `webmasters.readonly` scope, for example
from `gcloud auth application-default print-access-token` after logging in with that
scope). Without a token, `gsc report --rows export.json` analyses an exported list of
rows. The report lists quick wins (positions 4-20 with demand), page-one queries with
unusually low click-through, and queries split across several pages. The user sets the
token in their own environment; never ask them to paste it into the chat.

## What really crawls the site

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" logs /var/log/nginx/access.log
```

Per search engine and AI crawler: hits, days seen, status codes, error rate, most-fetched
paths, plus the bots never seen. Use it to answer:

- Is Googlebot spending its visits on real pages or on parameters and redirects?
- Are AI search bots getting 200s, or 403s from a firewall?
- Which bots never arrive at all (blocked upstream, or the site is unknown to them)?

User agents can be forged; verify important ones against the operator's published IP
ranges. Logs contain visitor IP addresses: treat the file as personal data and do not
share it.

## Monthly report

The audit covers the site. The outcomes live in the user's own accounts; ask for exports
or read access and never estimate these numbers:

| Source | Report |
|---|---|
| Search Console | Clicks, impressions, CTR, position; top queries and pages; this month vs last and vs a year ago |
| Search Console | Indexed pages, new "not indexed" reasons, Core Web Vitals, manual actions |
| Analytics | Organic sessions and conversions; referrals from AI assistants |
| Business profile | Searches, calls, direction requests, website clicks, new reviews and rating |
| Rank grid | SoLV and ATRP per keyword (`seo-geogrid`) |
| Audit | Score, category scores, regressions and fixes since last month |

Structure: what changed, why (as far as the evidence shows), what was done, what is next.
Report declines as declines. Compare like with like: seasonality makes month-on-month
misleading for many businesses, so include year-on-year.

## Reading Search Console

- **High impressions, low CTR, position under 10:** the title and description are not
  earning the click. Rewrite them (`seo-onpage`).
- **Positions 5-20:** closest to a gain. Improve the page and its internal links.
- **Query with several URLs:** cannibalisation (`seo-keywords`).
- **Sudden site-wide drop:** check for a deploy, a robots or `noindex` change, a manual
  action, then a confirmed Google update, in that order.

## Schedule

Weekly: audit and drift. Monthly: report, rank grids, review summary. After every deploy
that touches templates, routing or hosting config: audit the preview before it ships.
