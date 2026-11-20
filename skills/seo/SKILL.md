---
name: seo
description: Entry point for any SEO request - audits, technical fixes, content, keywords, schema, AI search (GEO), local SEO and Google Business Profile, rank grids, reviews, citations, e-commerce, international, links, migrations, monitoring. Use when the user says "SEO", "rank higher", "why am I not on Google", "audit my site", "get cited by ChatGPT", "Google Maps ranking" or names any of those areas.
---

# SEO

Route the request to the right skill, measure before advising, and never invent facts.

## The engine

Every skill here is backed by one command line tool with no dependencies and no API keys.
Run it from the plugin folder:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" <command> ...
```

Use `python3` where `python` is missing; use `seo-ranker <command>` if it was installed
with pip. For a site on the user's own machine add `--allow-private`.

| Command | What it does |
|---|---|
| `audit <url> --out seo-out` | Crawl, run 66 checks, score, write `audit.json`, `audit.md`, `audit.html` |
| `page <url>` | Page-level checks and passage scores for one URL |
| `citability <url>` | Which passages an answer engine could quote, and why |
| `robots <url>` / `robots --generate` | AI-crawler access matrix; write a robots.txt |
| `llms <url>` / `llms <url> --generate` | Validate or draft llms.txt |
| `schema <url>` / `schema --generate business.json` | Validate JSON-LD; write the organisation graph |
| `sitemap <url>` / `sitemap --generate urls.txt` | Validate or write a sitemap |
| `pages spec.json --out public` | Build static topic pages + sitemap + robots.txt + llms.txt |
| `geogrid plan|fetch|render|compare` | Local rank grid and heatmap |
| `local nap|citations|review-link` | NAP consistency, citation tracker, review request links |
| `keywords list.txt` | Cluster keywords and label intent |
| `logs access.log` | Which search and AI bots really visit |
| `drift compare before.json after.json` | Regressions between two audits |
| `fix audit.json --stack <host>` | Files and hosting snippets that fix the findings (nothing on the site is changed) |
| `render <url>` | Raw HTML vs what a local Chrome/Edge renders |
| `gsc report <property>` | Search Console quick wins, low CTR, cannibalisation (needs `GSC_ACCESS_TOKEN` or `--rows`) |
| `trend <folder>` | Score history across saved audits |
| `indexnow --host --key --urls` | Notify Bing and others of changed URLs (dry run unless `--send`) |
| `checks` | Every check, its category and weight |

## Routing

| The user wants | Skill |
|---|---|
| A full picture, a score, "what's wrong with my site" | `seo-audit` |
| Crawling, indexing, redirects, canonicals, JavaScript rendering, headers | `seo-technical` |
| Titles, descriptions, headings, internal anchors | `seo-onpage` |
| What to write, content quality, E-E-A-T, briefs, refreshes | `seo-content` |
| Keyword research, clustering, mapping keywords to pages | `seo-keywords` |
| JSON-LD, rich results | `seo-schema` |
| ChatGPT, Perplexity, Gemini, AI Overviews, llms.txt, AI crawlers | `seo-geo` |
| Google Business Profile, map pack, NAP, citations | `seo-local` |
| "Where do I rank across the city", heatmaps | `seo-geogrid` |
| Getting and answering reviews | `seo-reviews` |
| Landing pages for services, locations, menu or catalogue items | `seo-pages` |
| Speed, Core Web Vitals | `seo-performance` |
| Images, video, YouTube | `seo-media` |
| Internal linking, backlinks, digital PR | `seo-links` |
| Several languages or countries | `seo-international` |
| Product and category pages, Merchant Center | `seo-ecommerce` |
| Social profiles and link previews | `seo-social` |
| Redesign, domain change, platform move | `seo-migration` |
| Tracking, reporting, catching regressions | `seo-monitor` |
| A roadmap or strategy | `seo-plan` |
| Comparing against competitors | `seo-competitors` |

When a request spans several, start with `seo-audit`: its findings tell you which of the
others are worth the user's time.

## Rules that apply to every skill

1. **Measure first.** Run the tool and read its output before giving advice. Quote the
   evidence (URL, tag, value) next to each recommendation.
2. **Never invent facts.** No made-up statistics, review counts, awards, prices, opening
   hours or addresses. If a fact about the business is missing, ask for it or leave it out.
3. **Say what was not measured.** The audit lists unmeasured checks. Rankings, traffic,
   backlinks and Core Web Vitals field data need the user's own Search Console, analytics
   or an API key; do not estimate them.
4. **No guarantees.** Nobody can promise a ranking or a date. Say what a fix changes and
   why it should help.
5. **Order by impact.** The audit's `impact` field is the number of score points a fix is
   worth. Lead with the largest, and separate "blocks indexing" from "polish".
6. **Stay inside search engine and platform policies.** No fake or incentivised reviews,
   no doorway pages, no hidden text for users, no paid links passed off as editorial, no
   scraping behind a login. If the user asks for one of these, say why not and offer the
   legitimate route.
7. **Change the site only when asked.** An audit is read-only. Edit files when the user
   asks for fixes, and re-run the relevant command afterwards to confirm the check passes.
