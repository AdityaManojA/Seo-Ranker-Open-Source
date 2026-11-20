# Research notes

What was studied before building this, what was kept, and what was done differently.

## Sources

1. A production site: a Vite + React single-page app on static hosting for a cafe, whose
   SEO was rebuilt over several audit rounds.
2. [claude-seo](https://github.com/AgriciDaniel/claude-seo) (MIT): a large Claude Code
   skill pack for SEO.
3. [geo-seo-claude](https://github.com/zubair-trabzada/geo-seo-claude) (MIT): a skill pack
   for AI-search optimisation.
4. The public marketing pages of a commercial local-SEO platform, read to list what such a
   service offers. Only public HTML, robots.txt, sitemap and llms.txt were fetched.

Ideas were taken from all four. No code or prose was copied.

## 1. Lessons from the production single-page app

What moved that site, in the order it mattered:

| Problem found | Fix | Where it lives here |
|---|---|---|
| The app served an empty `<div id="root">` to crawlers | Static HTML pages generated at build time from the same data the app uses | `pages` command, `seo-pages` skill, `ssr_content` check |
| A catch-all rewrite to `index.html` made every unknown URL a 200 copy of the home page | Rewrite only real routes; give each its own HTML shell | `soft_404` check, `seo-technical` skill |
| The privacy page was indexed under the home page's title | Own title and canonical, `noindex, follow`, left out of the sitemap | `canonical`, `unique_titles` checks |
| Schema pointed at an `@id` defined only on another page | Repeat the organisation node on every page | `schema_ids` check; the generator does this by default |
| Coordinates in schema were about 220 m off; the map link opened the mall, not the shop | Take both from the business's own listing | `geo_precision`, `map_link` checks |
| Prices in page copy drifted from the menu | Interpolate copy from live data at build time | `seo-pages` skill: generate the spec from the database |
| The same exact-match anchor linked every page to every other | A `from -> to -> anchor` matrix | `anchors` in the page spec |
| The PageSpeed API returned 429 and the audit tool scored performance as 0 | | Unmeasured checks are excluded, and the category's weight shrinks |
| Two different scorers gave 89 and 100 for the same site | | One scoring formula, in code, versioned |
| A brand name that sounded like a different kind of business | `alternateName`, `disambiguatingDescription`, state what it is | `seo-schema` skill |
| On-page fixes ran out before results did | The remaining gains were the business profile, the `www` redirect and listings | `host_consolidation` check, `seo-local` skill |

Also kept: non-blocking font loading, preloading the main image, long-cache hashed assets
with `no-cache` HTML, `X-Robots-Tag` on private routes, a `<noscript>` fallback, separate
OG tags per page, and facts kept identical across footer, schema and llms.txt.

One technique was deliberately not carried over: pre-rendered text that is visually hidden
and then replaced by the app. If the hidden text and the rendered page say the same thing
it is tolerable, but it is too easy to let them diverge into cloaking. The generator here
writes pages that are visible as they are.

## 2. What the existing skill packs do well, and their gaps

**Kept as ideas:** routing through one hub skill; splitting AI crawlers by purpose so
training and search access are never merged into one finding; treating retired rich-result
types as information rather than errors; refusing to show a backlink score without data;
quality gates on templated pages; a drift comparison between audits.

**Done differently:**

| Observed | Here |
|---|---|
| The model computes the weighted score, so runs disagree | Code computes it; the model reports it |
| Scoring formulas differ between files of the same project | One registry: `seoranker/checks.py` |
| Site crawl depends on the model fetching pages, or on a paid crawler | Built-in crawler that obeys robots.txt |
| Rank grids, keyword data and reviews require a paid API | Grid works from a CSV filled any way you like, with an optional official-API fetch |
| robots.txt parsers that mishandle grouped agents, case and precedence | RFC 9309 parser with tests for each case |
| Unsourced statistics presented as fact ("X% of citations come from...") | None. Thresholds cite a source or are labelled as convention or judgement |
| An llms.txt generator that invents a contact email | Generators emit only what the profile contains; tested |
| Heavy dependency sets, bash launchers, macOS-only PDF paths | Standard library only; one `run.py`; CI on three operating systems |
| Sales tooling: proposals with ROI tables, declines reframed as opportunities | Left out. Reports state declines as declines |
| Little or no test coverage of the scoring code | Offline tests including an end-to-end audit of a generated site |

**Not covered by either, added here:** log analysis of search and AI crawlers, citation
planning and NAP checking, review request and reply workflow, a static page generator,
social previews and cross-channel posting, migrations.

## 3. What a managed local-SEO platform sells

Such platforms bundle these services, typically per location per month. Each maps to
something here that a business owner or agency can run themselves:

| Service offered | Open equivalent |
|---|---|
| Google Business Profile management and scheduled posts | `seo-local` checklist; post drafting in `seo-social` |
| Profile health score | `audit --local yes` for the site side; the profile checklist for the rest |
| Ranking heatmap and competitor heatmap | `geogrid plan/fetch/render/compare` |
| Review requests by WhatsApp and SMS, QR codes | `local review-link`, `seo-reviews` |
| AI-written review replies | `seo-reviews` reply method |
| Citations across dozens of directories, NAP sync, duplicate cleanup | `local citations`, `local nap` |
| Social auto-publishing | `seo-social`: one update, every channel |
| AI SEO for ChatGPT, Gemini, AI Mode | `seo-geo`, `robots`, `citability`, `llms` |
| YouTube video creation and publishing | `seo-media` |
| Website SEO: on-page, technical, internal linking, speed | `audit`, `seo-technical`, `seo-onpage`, `seo-links`, `seo-performance` |
| Schema markup | `schema`, `seo-schema` |
| GEO-optimised content and a content calendar | `seo-content`, `seo-keywords`, `seo-pages` |
| Lead and analytics dashboard | `seo-monitor` monthly report |

Two honest differences. A platform automates publishing through account integrations;
this toolkit drafts and tracks, and a person presses publish. And marketing pages for such
services often promise a position or a timeframe; nothing here does, because proximity
and competition make any such promise unkeepable.

## 4. A note on the reverse-engineering tool

The brief suggested [rea](https://github.com/morluto/rea) for analysing the commercial
platform's site. It was not used: it refused to start on the Node.js version available
(it needs 22.23.4 or newer), and the site turned out to be static HTML with inline
scripts, readable directly, where rea's web analysis targets JavaScript application
bundles. Its responsible
use terms were followed regardless: only public marketing pages were read, nothing behind
a login, and no proprietary code or assets were reproduced.
