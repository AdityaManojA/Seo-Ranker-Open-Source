---
name: seo-competitors
description: Competitor SEO analysis - audit rival sites with the same checks, compare scores, find the pages, topics, schema and local signals they have and you lack. Use for "competitor analysis", "why does my competitor outrank me", "compare my site with", "SEO gap analysis", "who am I up against".
---

# Competitors

## Who they are

Competitors in search are whoever ranks for the queries, not who the owner names. Search
the three to five most valuable queries (and for local, look at the map results from the
business's own area) and list the sites that keep appearing. Separate direct rivals from
directories, marketplaces and publishers: those need a different response (get listed, or
target queries they serve poorly).

## Measure them the same way

Only public pages, at the default polite crawl rate:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <your-url> --max-pages 30 --out seo-out/us
python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <rival-url> --max-pages 30 --out seo-out/rival-1
```

Use the same `--max-pages` for each so scores compare. The crawler obeys each site's
robots.txt; if a site disallows it, respect that and review it by hand.

## Compare

Build a table from the `audit.json` files:

| | Us | Rival 1 | Rival 2 |
|---|---|---|---|
| Overall score | | | |
| Each category score | | | |
| Pages found / average words | | | |
| Schema types used | | | |
| AI search bots allowed | | | |
| llms.txt | | | |

Then look at what the numbers cannot show:

- **Pages they have that we lack:** read their navigation and sitemap. Which services,
  locations, comparisons, guides and FAQs exist there and not here? Each is a candidate
  for the keyword map.
- **How their best page answers the query:** structure, depth, proof, media. What would a
  better page contain?
- **Titles and descriptions** in the results: what promise earns their click?
- **Local:** primary category, review count, rating and recency, photos, posts, whether
  owners reply. Rank grids for the same keyword show where each is strong (`seo-geogrid`).
- **Mentions:** where they are listed, reviewed and written about that we are not.
- **Assistants:** ask the customer's questions in ChatGPT, Perplexity and Gemini; note
  who is named and which sources are cited.

Backlink counts, traffic and keyword rankings of another site need a paid index. Without
one, say they were not measured; do not estimate them.

## Turn it into actions

For each gap: what they have, the evidence, what to build, and why ours will be better
rather than a copy. A higher audit score than a rival does not mean outranking them: the
score covers what is measurable on the site, while relevance, reputation and proximity
decide positions.

## Boundaries

Learn from structure and coverage. Do not copy their text, images or markup, do not use
their brand name in ways that mislead, do not post reviews about them, and do not crawl
harder than the default rate or behind a login.
