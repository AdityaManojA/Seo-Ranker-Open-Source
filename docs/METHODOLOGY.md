# Methodology

How the score is computed, what each number means, and where the numbers come from.

## The score

1. Every check returns `pass`, `warn`, `fail` or `na`, with evidence.
2. A check earns 1 for `pass`, 0.5 for `warn`, 0 for `fail`. A page-level check run on
   many pages earns the mean across the pages where it could be measured.
3. A **category score** is `100 x sum(weight x earned) / sum(weight)` over its measured
   checks.
4. A category's weight is scaled by **coverage**: the share of its check weight that was
   measured. Performance has 41 points of check weight; without PageSpeed data only 18
   are measurable, so performance counts 10 x 18/41 = 4.4 instead of 10.
5. The **overall score** is the mean of category scores weighted by those scaled weights.
6. Each finding's **impact** is the number of overall points it costs. Findings are
   reported in impact order.

`na` checks are left out at every step and listed under `unmeasured`. A missing API key,
a site with no field data, or a check that does not apply can never lower or raise a
score. The scoring version is recorded in every `audit.json`; if the formula changes, the
version changes, and scores from different versions should not be compared.

Grades: A 90+, B 80-89, C 70-79, D 55-69, F below 55.

## Category weights

| Category | Weight | Reasoning |
|---|---:|---|
| Technical | 20 | A page that cannot be crawled or indexed makes everything else moot |
| On-page | 14 | Titles and headings are the clearest relevance signals a site controls |
| Content | 13 | Only floors are scriptable; real quality review is done by the skills |
| AI search | 13 | Access and quotability decide whether assistants can use a page at all |
| Structured data | 10 | Eligibility for rich results and unambiguous entity facts |
| Performance | 10 | A confirmed but modest ranking input; large effect on users |
| Local SEO | 10 | Scored only when a physical business is detected or `--local yes` |
| Links | 7 | Internal only; backlinks are not measurable without an index |
| Images | 5 | |
| Social previews | 3 | Affects clicks on shared links, not rankings |
| International | 2 | Scored only when hreflang is present |

These weights are a judgement, written down so they can be disputed. They are not derived
from a ranking study, and no public study could justify them to the point. What matters
is that they are fixed, visible in `seoranker/checks.py`, and applied by code.

## Thresholds and their sources

| Check | Threshold | Source |
|---|---|---|
| Core Web Vitals | LCP 2.5 s / 4.0 s, INP 200 ms / 500 ms, CLS 0.1 / 0.25 at p75 | web.dev, Google Search Central |
| Title | 15-60 characters | Convention. Google truncates by pixel width, roughly 600 px; 60 characters is the usual safe proxy |
| Meta description | 70-160 characters | Convention, same reason. Not a ranking factor |
| Word count | 300 pass, 150 warn | A floor to catch empty pages, not a target. Google states no minimum |
| Readability | Flesch reading ease 50; fails only below 30 with sentences averaging over 20 words | Flesch 1948 formula, English only; skipped for other languages. Technical vocabulary lowers the score without making text badly written, so short sentences cap the result at a warning |
| Near-duplicate | Jaccard over 0.8 on 5-word shingles | Standard near-duplicate detection |
| robots.txt | Longest match wins, Allow wins ties, case-insensitive agents, grouped agents; rules match path plus query | RFC 9309 |
| Crawl-delay | Obeyed from the applicable group, capped at 120 s between requests | Not in RFC 9309, but a site's stated wish. The cap is a judgement so a typo such as 86400 cannot stall an audit |
| Sitemap | W3C datetime `lastmod`; no `priority` or `changefreq` generated | sitemaps.org; Google documents ignoring both |
| hreflang | ISO 639-1 language, ISO 15924 script, ISO 3166-1 region | Google Search Central |
| Schema required properties | Per type, in `data/schema_types.json` | Google's structured data documentation, schema.org |
| Self-serving reviews | `aggregateRating`/`review` on own LocalBusiness or Organization | Google review snippet guidelines |
| Coordinates | 4+ decimal places | Four decimals is about 11 m |
| Unprovable superlatives | "best", "#1", "premier", "leading", "top-rated" and similar in title, description, H1 or schema name | Judgement. Google rewrites titles that read as promotional, and claims a page cannot back weaken trust. A warning, never a failure |
| Render parity | Raw HTML has under 30% (fail) or 70% (warn) of the rendered words; or over twice the rendered words and 300 more | Judgement. The second case is text crawlers receive that visitors are not shown |
| Mirror hosts | Each mirror must redirect to, or canonicalise to, the main host | Google Search Central on duplicate URLs |

## Citability

`seoranker/citability.py` scores each passage of 25 or more words out of 100:

| Signal | Points | Test |
|---|---:|---|
| Answers first | 25 | First sentence is a definite statement that does not open with a pronoun (12 if it merely avoids the pronoun) |
| Stands alone | 20 | Passage does not open by pointing outside itself ("this", "it", "they") |
| Quotable length | 20 | 40-200 words (10 for 25-320) |
| Specifics | 20 | Numbers with units, prices, percentages; a named source |
| Question heading | 10 | The heading above reads as a question (4 for any heading) |
| Directness | 5 | No hedging or filler phrases |

The page score is the mean of the best five passages, because an engine quotes a passage,
not a page.

This is a checklist expressed as a number. The signals are properties retrieval systems
plausibly reward; the point values are a judgement. No claim is made that a score of 70
earns more citations than 60, and nobody outside the AI companies can verify such a
claim. Use it to find weak passages and to confirm a rewrite improved them.

## AI crawlers

`data/ai_crawlers.json` lists each bot's robots.txt token, operator and purpose:

- `training`: collects data for model training.
- `search`: builds an AI search index.
- `user`: fetches a page because a person asked.

The audit fails `ai_search_bots` only when a `search` or `user` bot of a major operator is
blocked. Blocking training crawlers is reported as a policy choice. The list changes
often; each entry links to the operator's documentation, which is the authority.

## Rank grid metrics

- **ARP**: mean rank over points where the business was found in the top 20.
- **ATRP**: mean rank over all measured points, with "not found" counted as 21.
- **SoLV**: percentage of measured points where the business ranks in the top 3.

Unmeasured points (blank `rank`) are excluded from all three.

## What is deliberately not scored

- **llms.txt** carries a weight of 2 in a 31-point category. It is a proposal that no
  major assistant has confirmed using; it is cheap, so it is checked, and that is all.
- **Keyword density, meta keywords, text-to-HTML ratio, "LSI keywords"**: no evidence
  they matter.
- **E-E-A-T as a number**: it is a human judgement. The content skill asks for a verdict
  with quotes from the page instead.
- **Domain or page "authority"**: third-party metrics, not used by search engines, and
  not computable here.
- **Backlinks, rankings, traffic**: not measurable without external data, so absent
  rather than estimated.
