# Session history: seo-ranker

Handover notes for the next agent. Written 2026-11-23. Covers everything done so far
across the conversation that built this repository.

## The goal

The user (Aditya Manoj) asked for a public, open-source SEO toolkit "for any SEO related
use, covering all aspects", built by studying:

1. `D:\Projects\TheWhiskeyBusiness` - their own Vite + React + Firebase cafe site, whose
   SEO was rebuilt over several audit rounds.
2. [claude-seo](https://github.com/AgriciDaniel/claude-seo) - MIT Claude Code SEO skill pack.
3. [geo-seo-claude](https://github.com/zubair-trabzada/geo-seo-claude) - MIT AI-search skill pack.
4. [rankmap.in](https://www.rankmap.in/) - a commercial Indian local-SEO platform
   (₹4,999 / ₹11,999 per month plans), to be "reverse engineered" with
   [rea](https://github.com/morluto/rea).

No code or prose was copied from any source. `docs/RESEARCH.md` records what was learned
from each and what this project does differently.

## Where things stand

- **Repo:** `D:\Projects\Seo-Ranker-Open-Source`, public at
  https://github.com/AdityaManojA/Seo-Ranker-Open-Source, branch `main`, in sync with
  origin, working tree clean (before this file).
- **Commits (oldest first):**
  - `46b5608` initial toolkit
  - `5d77bd8` false positives found auditing the user's portfolio
  - `9dbc67b` fix mode, rendering, Search Console, trend, new checks; data corrected
  - `e26198f` false positives found auditing 30 public sites
  - `2c5afd2` CI on Python 3.10 and 3.14
- **Tests:** 53, all offline, `python -m unittest discover -s tests`. CI passes on
  Windows, macOS and Linux with Python 3.10 and 3.14.
- **Plugin:** `claude plugin validate .` passes clean. A fresh headless session with
  `--plugin-dir` discovered all 22 skills and ran an audit through `seo-audit` correctly.

## What the repository is

Two layers:

- **`seoranker/`** - standard-library-only Python CLI (`python run.py <command>`, or
  `seo-ranker` after `pip install .`). No API keys needed for the core.
- **`skills/*/SKILL.md`** - 22 agent skills (`seo` hub router plus 21 specialists) that run
  the CLI for measurement and add judgement. Plugin manifest in `.claude-plugin/`.

### Commands

| Command | Purpose |
|---|---|
| `audit <url>` | Crawl, run 66 checks in 11 categories, score. `--max-pages`, `--psi`, `--render`, `--mirror`, `--local`, `--fail-under`, `--out` |
| `page`, `citability` | One page's checks; passage quotability score |
| `robots` | AI crawler access matrix (26 bots by operator/purpose); `--generate` |
| `llms`, `sitemap`, `schema` | Validate or generate each |
| `pages spec.json` | Static topic pages + sitemap + robots.txt + llms.txt, with quality gates |
| `fix audit.json --stack X` | Writes the files and hosting snippets that fix findings (changes nothing on the site) |
| `render <url>` | Raw HTML vs local Chrome/Edge render, both directions |
| `gsc report/inspect/sites` | Search Console analysis (needs `GSC_ACCESS_TOKEN` or `--rows` export) |
| `trend <folder>` | Score history from saved audits |
| `geogrid plan/fetch/render/compare` | Local rank grid heatmaps |
| `local citations/nap/review-link` | Directory tracker, NAP checks, review links |
| `keywords`, `logs`, `drift`, `indexnow`, `checks` | Clustering, crawler logs, audit diff, IndexNow, list checks |

### Design rules (also in AGENTS.md and CONTRIBUTING.md)

- Score is computed by code from one formula (`seoranker/checks.py` REGISTRY +
  `audit.py`), never by the model. `scoring_version` is in every audit.json.
- Unmeasurable checks return `na`, are excluded, and shrink their category's weight.
- No invented facts or unsourced statistics. Thresholds are sourced or labelled
  convention/judgement in `docs/METHODOLOGY.md`.
- Generators emit only what their input contains (missing descriptions become TODO).
- Crawler obeys robots.txt, rate-limits, identifies itself, refuses private hosts unless
  `--allow-private`, and backs off on HTTP 429.

## Key lessons and decisions

- **From TheWhiskeyBusiness:** build-time static pages for the SPA, no catch-all rewrite
  (soft 404s), organisation node repeated on every page so `@id`s resolve, identical NAP
  everywhere, varied anchor text matrix. Its old scorers disagreed (89 vs 100), and one
  scored performance 0 on a PageSpeed 429, which is why unmeasured = excluded here.
- **Field testing matters most.** Every new site exposed false positives. The 30-site run
  (news, docs, government, SaaS, shops, local, portfolios) found about 20; all fixed with
  regression tests. Harness for repeating it: `widetest.py` and `aggregate.py` were in the
  old session scratchpad and may be gone; recreate if needed (audit each site with
  `max_pages=6`, then group fail/warn findings by check across sites and read the
  evidence).
- **Data was fact-checked** against operator docs and Google Search Central on
  2026-11-20. Amazonbot is training (search is Amzn-SearchBot); `cohere-ai` removed;
  Article and Organization have no Google-required properties; FAQ rich results ended
  7 May 2026.
- **rea was not used:** it requires Node 22.23.4+ and this machine has 22.20.0; rankmap.in
  turned out to be static HTML, read directly.
- **Gotcha for agents on this machine:** bash heredocs here eat one level of backslashes
  (`\\b` became a backspace character once). For edits containing backslashes, write a
  Python script with the Write tool and run it, or use the Edit tool.
- **Minimum Python is 3.10**, because GitHub's Ubuntu 26.04 runners no longer have 3.9.

## Related work in another project

`D:\Projects\AdityaManoj-Portfolio-2\my-portfolio` (the user's portfolio,
https://adityaaa.web.app) was audited and fixed. **These changes are uncommitted and not
deployed**, and they sit alongside the user's own uncommitted edits in the same files:

- `firebase.json`: removed the `**` → `/index.html` rewrite on both hosting sites
  (`adityaaa`, `xo-aditya`); added `public/404.html` (noindex). Verified on the Firebase
  emulator: real pages 200, unknown URLs 404.
- `vite.config.ts`, `src/App.tsx`, `public/privacy.html`: titles shortened to 60
  characters or fewer; schema business name set to "Aditya Manoj"; `openingHoursSpecification`
  Wednesday-Friday 09:00-21:00 IST. The user said Saturday is shorter but gave no times
  and chose to leave Saturday out.
- **Open issue found by `audit --render`:** the pre-rendered home page HTML has about 900
  words of "premier / best price" copy, but the rendered page shows a project carousel of
  about 150 words. Google can treat that as cloaking. The fix is to make the pre-rendered
  text match what visitors see. Not changed.
- Readability warnings were left alone (technical vocabulary, short sentences).

## Open items that need the user

- Test `gsc` against real Search Console data (needs their Google login and
  `GSC_ACCESS_TOKEN`). Only tested with sample rows.
- Test `geogrid fetch` (needs a billed `GOOGLE_MAPS_API_KEY`). Only tested with mocks.
- Plugin `author` is "seo-ranker contributors"; the user may want their name.
- Portfolio: review the diff, commit and deploy; fix the hidden-text issue above.
- Their Claude CLI sign-in on this machine expires around 2026-11-23 to 2026-11-26:
  `claude auth login`.
- Two sites (bluebottlecoffee.com, apollohospitals.com) block the crawler with 403; the
  tool reports this clearly and must not try to get around it.

## Ideas not yet built

- AI answer sampling (ask assistants customer questions, record citations): needs paid
  API keys; deliberately not built unverified.
- Google Business Profile API integration (read profile, reviews, insights).
- More field testing on 30+ further sites, especially non-English, large e-commerce and
  small local businesses.
- A single dashboard combining audit, rank grid, reviews and Search Console over time;
  client-ready PDF report.
- Scheduled audits and rank grids.
