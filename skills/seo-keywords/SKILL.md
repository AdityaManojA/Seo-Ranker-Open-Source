---
name: seo-keywords
description: Keyword research, clustering, search intent and mapping keywords to pages, plus cannibalisation checks. Use for "keyword research", "what should I rank for", "cluster these keywords", "which page should target this", "keyword map", "cannibalisation".
---

# Keywords

## Where the data comes from

The tool does not have search volumes. Use, in this order:

1. **Search Console** (Performance > Queries): the queries the site already appears for.
   Real, free, and the best source for an existing site. Export 16 months.
2. **Google Keyword Planner** (free with an Ads account) or any keyword tool the user has.
3. **The search results themselves**: autocomplete, "People also ask", related searches,
   and what the top results cover.
4. **The business:** what customers ask on the phone, in reviews and in messages.

If none are available, build the list from 3 and 4 and say plainly that there is no
volume data behind it. Never quote a search volume you did not get from a tool.

## Cluster

Put one keyword per line in a file and run:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" keywords keywords.txt
```

It groups keywords that share their main terms and labels each group's intent:
`transactional`, `local`, `commercial`, `navigational` or `informational`, with the page
type that fits. It works on wording only, so review the groups: merge two that the same
page would satisfy, split one that mixes goals. The reliable test is the results page:
if two queries show mostly the same results, one page serves both.

## Map

Produce a keyword map as a table:

| Cluster | Intent | Target page (existing URL or NEW) | Primary query | Supporting queries | Action |
|---|---|---|---|---|---|

Rules:

- **One page per cluster, one cluster per page.** Two pages on one cluster compete.
- Match page type to intent: a "price" query needs a page showing prices, a "near me"
  query needs the business profile and a location page, a "how to" needs a guide.
- Prioritise by: how close the query is to a sale, whether the business can truly answer
  it better than what ranks, and current position (queries at positions 5-20 move fastest).
- For a new or small site, choose specific queries (service + city, product + attribute)
  over broad ones.

## Cannibalisation

In Search Console, filter one query and open the Pages tab. If several URLs share the
impressions and swap positions, pick one as the target, fold the others' content into it,
301 them, and repoint internal links.

## Local and India-specific notes

- Local queries are usually `<service> in <area>` and `<service> near me`. "Near me" is
  served by the business profile and proximity; you cannot rank for it by writing it on
  a page.
- People search in English, in their own language, and in a mix of both, often
  transliterated. Check Search Console for the spellings and languages real visitors use,
  including common misspellings of the brand, and list those in `alternateName`.
