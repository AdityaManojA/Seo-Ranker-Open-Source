# seo-ranker

An open-source SEO toolkit for any website: classic SEO, AI search (GEO) and local SEO.
It has two layers.

- **An audit engine** in plain Python. No dependencies, no API keys, no accounts. It
  crawls a site, runs 66 checks, and returns a score you can reproduce, with the
  evidence behind every finding.
- **22 agent skills** for Claude Code (and any agent that reads `SKILL.md` files) that
  use the engine for measurement and add the judgement a script cannot: content quality,
  strategy, Google Business Profile, reviews, link earning, migrations.

```
$ python run.py audit https://example.com --out seo-out
Auditing https://example.com/
  [2/25] 200 https://example.com/pricing
  ...
Score 84/100 (grade B). Wrote audit.json, audit.md, audit.html to seo-out
```

## Why another SEO toolkit

Existing agent skill packs for SEO are mostly prompts: the model reads a page and decides
the score, so two runs disagree, and anything that needs data waits on a paid API. This
project is built the other way round.

| | seo-ranker |
|---|---|
| Score | Computed by code from a published formula. Same site, same score |
| Missing data | Excluded from the score and listed as "not measured". Never counted as zero, never guessed |
| Setup | Python 3.10+. Nothing to install, nothing to sign up for |
| Platforms | Windows, macOS, Linux; the CI workflow runs the tests on all three |
| Field-tested | Audited 30 public sites of every kind (news, docs, government, SaaS, shops, local businesses, portfolios). Every false positive found became a regression test |
| Evidence | Every finding carries what was found, on which URLs, and the fix |
| Claims | No invented statistics. Heuristics are labelled as heuristics |
| Coverage | Site SEO, AI search, and the local work (rank grids, citations, NAP, reviews) usually sold as a monthly service |

## Install

**Run from a checkout** (nothing installed):

```
git clone <this-repo-url> seo-ranker
cd seo-ranker
python run.py audit https://your-site.com --out seo-out
```

**As a command:** `pip install .` then `seo-ranker audit https://your-site.com`.

**As a Claude Code plugin:** `/plugin marketplace add <owner>/<repo>` then
`/plugin install seo-ranker@seo-ranker`. Then ask in plain words: "audit my site",
"why am I not in the map pack", "write schema for my clinic".

**Other agents** (Codex, Cursor, Gemini CLI and others): point the agent at `AGENTS.md`.

## Commands

| Command | Purpose |
|---|---|
| `audit <url>` | Crawl and score a site. `--max-pages`, `--psi`, `--render`, `--mirror URL`, `--local yes`, `--fail-under`, `--out` |
| `page <url>` | Page-level checks for one URL |
| `citability <url>` | Score passages for how quotable they are to an answer engine |
| `robots <url>` | Parse robots.txt; show access for 26 AI crawlers by operator and purpose |
| `robots --generate` | Write robots.txt. `--block-training` keeps AI search, blocks training |
| `llms <url>` | Validate llms.txt; `--generate` drafts one from the site |
| `schema <url>` | Validate JSON-LD: required properties, dangling `@id`s, placeholders, retired types |
| `schema --generate business.json` | Write the WebSite + Organization/LocalBusiness graph |
| `sitemap <url>` | Validate a sitemap; `--generate urls.txt` writes one |
| `pages spec.json` | Build static topic pages with schema, plus sitemap, robots.txt, llms.txt |
| `geogrid plan/fetch/render/compare` | Local rank grid: points, ranks, heatmap, change over time |
| `local citations business.json` | Directory tracking sheet with the exact NAP to paste |
| `local nap business.json --urls f` | Check listings for name, address and phone mismatches |
| `local review-link --place-id X` | Direct review link and a WhatsApp request link |
| `keywords list.txt` | Cluster keywords, label intent, suggest a page type |
| `logs access.log` | Hits, status codes and paths per search and AI crawler |
| `drift compare a.json b.json` | Regressions and improvements between two audits |
| `fix audit.json --stack firebase` | Write the files and hosting snippets that fix the findings: robots.txt, sitemap, llms.txt, 404 page, head tags, headers and redirects for Firebase, Netlify, Vercel, nginx, Apache or Cloudflare |
| `render <url>` | Compare raw HTML with what a local Chrome or Edge renders |
| `gsc report <property>` | Search Console: quick wins at positions 4-20, low click-through, cannibalisation, top queries and pages |
| `gsc inspect <property> --url U` | Google's index status and chosen canonical for URLs |
| `trend <folder>` | Score history across saved audits, as a table or chart |
| `indexnow` | Notify Bing and others of changed URLs (dry run unless `--send`) |
| `checks` | Print every check with its category and weight |

Add `--allow-private` to audit `localhost` or a staging server on a private address.

## What gets checked

Eleven categories; weights are in `seoranker/checks.py` and explained in
[docs/METHODOLOGY.md](docs/METHODOLOGY.md).

| Category | Weight | Examples |
|---|---:|---|
| Technical | 20 | HTTPS, www/apex consolidation, mirror hosts, robots.txt, sitemap, real 404s, canonicals, noindex, JavaScript-dependent content, raw vs rendered parity, redirect chains, security headers |
| On-page | 14 | Titles, descriptions, H1, heading order, duplicates across pages |
| Content | 13 | Thin pages, readability, bylines and dates, unprovable superlatives, trust pages, near-duplicates |
| AI search (GEO) | 13 | AI search and assistant bot access, citable passages, question structure, snippet restrictions, llms.txt |
| Structured data | 10 | Valid JSON-LD, required properties, resolvable `@id`s, entity node with `sameAs`, breadcrumbs, self-serving ratings |
| Performance | 10 | Core Web Vitals field data and Lighthouse via PageSpeed Insights (`--psi`); render-blocking resources, compression, HTML size |
| Local SEO | 10 | LocalBusiness completeness, NAP visible and matching schema, tap-to-call, map link, coordinate precision |
| Links | 7 | Broken internal links, orphan pages, anchor text, thin internal linking |
| Images | 5 | Alt attributes, dimensions, lazy loading, modern formats |
| Social previews | 3 | Open Graph and Twitter card tags |
| International | 2 | hreflang validity and reciprocity |

Local and international are scored only when they apply.

## Skills

| Skill | Covers |
|---|---|
| `seo` | Entry point and router |
| `seo-audit` | Full audit and prioritised report |
| `seo-technical` | Crawling, indexing, canonicals, redirects, single-page apps |
| `seo-onpage` | Titles, descriptions, headings, anchors |
| `seo-content` | Quality review, E-E-A-T, briefs, refreshes, pruning |
| `seo-keywords` | Research sources, clustering, keyword map, cannibalisation |
| `seo-schema` | JSON-LD validation and generation |
| `seo-geo` | ChatGPT, Claude, Perplexity, Gemini, AI Overviews: access, citability, entity, llms.txt |
| `seo-local` | Google Business Profile, NAP, citations, local pages |
| `seo-geogrid` | Rank grid heatmaps and tracking |
| `seo-reviews` | Review requests and replies, within platform policy |
| `seo-pages` | Static landing-page generator with quality gates |
| `seo-performance` | Core Web Vitals |
| `seo-media` | Images, video, YouTube |
| `seo-links` | Internal linking, earning links, disavow |
| `seo-international` | hreflang and multi-market structure |
| `seo-ecommerce` | Product and category pages, facets, Merchant Center |
| `seo-social` | Link previews, profiles, one update across channels |
| `seo-migration` | Redesigns and domain moves |
| `seo-monitor` | Drift, CI gates, log analysis, monthly reporting |
| `seo-plan` | Strategy and 30/60/90-day roadmap |
| `seo-competitors` | Like-for-like competitor comparison |

## A local business, start to finish

```
# 1. Describe the business once
cp examples/business.json business.json      # edit with real, confirmed facts

# 2. Audit the site
python run.py audit https://your-site.com --local yes --out seo-out

# 3. Schema, robots.txt, llms.txt
python run.py schema --generate business.json
python run.py robots --generate --sitemap https://your-site.com/sitemap.xml --disallow /admin

# 4. Service and location pages (see examples/pages.json)
python run.py pages pages.json --out public

# 5. Listings
python run.py local citations business.json --out citations.csv
python run.py local nap business.json --urls listings.txt

# 6. Reviews
python run.py local review-link --place-id <PLACE_ID> business.json

# 7. Where you rank across the area
python run.py geogrid plan --lat 9.96581 --lng 76.24213 --size 7 --keyword "bakery" --out grid.csv
python run.py geogrid render grid.csv --keyword "bakery"

# 8. Next month: what changed
python run.py drift compare seo-out/audit.json seo-out-next/audit.json
```

## What it does not do

Stated up front, because these are where SEO tools usually overclaim:

- **No rankings or traffic without your Search Console.** `gsc` reads them with your own
  token (or an export). Search volumes and backlink counts need a paid index; nothing here
  estimates them.
- **No Core Web Vitals without `--psi`**, and no field data for sites with too little
  traffic. Performance is then marked partly unmeasured and weighted down.
- **JavaScript rendering only with a browser you have.** The crawler reads the HTML a
  server returns, which is what most AI crawlers see. `--render` and `render` use a local
  Chrome or Edge to compare; without one, that check is "not measured".
- **No posting, listing creation or review sending.** The tool drafts and tracks; the
  business owner publishes.
- **Rank grids need rank data** from the Places API (your key), a rank tracker, or manual
  checks. Nothing here scrapes Google result pages.
- **The citability score is a writing heuristic**, not a measurement of citations.
- **A high score is not a ranking.** It means nothing measurable on the site is holding
  it back. Relevance, reputation and, for local search, distance decide positions.

## Responsible use

The crawler identifies itself, obeys robots.txt, waits between requests, and refuses
private addresses unless told otherwise. Audit sites you own or are allowed to assess.
The skills decline fake reviews, review gating, doorway pages, hidden text and bought
links, and say why.

## Development

```
python -m unittest discover -s tests -v
```

The tests are offline: they generate the example site, serve it on localhost, and audit
it. See [CONTRIBUTING.md](CONTRIBUTING.md). To add a check, add one entry to `REGISTRY` in
`seoranker/checks.py` and one result in `page_checks`, `site_checks` or `cross_checks`.

## Acknowledgements

The design was informed by studying two MIT-licensed skill packs,
[claude-seo](https://github.com/AgriciDaniel/claude-seo) and
[geo-seo-claude](https://github.com/zubair-trabzada/geo-seo-claude), and by a production
single-page app whose SEO was rebuilt from static pre-rendered pages. No code or text was
copied from them. [docs/RESEARCH.md](docs/RESEARCH.md) records what was learned and what
this project does differently.

## License

MIT
