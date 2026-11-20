---
name: seo-content
description: Content for search - quality review, E-E-A-T, thin and duplicate pages, content briefs, refreshing old pages, pruning. Use for "improve my content", "content audit", "write a brief", "why is this page not ranking", "E-E-A-T", "update old blog posts".
---

# Content

Measure with `python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url>` (checks `word_count`,
`readability`, `author_date`, `trust_pages`, `duplicate_content`) and `page <url>` for one
page. Those are floors. The review below is the real work.

## Review a page

Read the page as its intended visitor and answer, with quotes from the page:

1. **What question is this page for, and is it answered in the first screen?**
2. **Experience:** is there anything only someone who did the thing could write: own
   photos, numbers, process, mistakes, prices?
3. **Expertise:** is it correct and complete? Who wrote it, and can a reader tell why they
   should be believed?
4. **Authority:** would another site in this field link to it? Does it cite sources for
   claims that need one?
5. **Trust:** real contact details, prices, policies, dates; nothing exaggerated. For
   health, money, legal and safety topics the bar is much higher: named, qualified authors
   and sourced claims.
6. **What is missing** that the top results for this query cover? What is padding?

Give each of the four E-E-A-T dimensions a short verdict with evidence. Do not produce a
numeric E-E-A-T score: it is a judgement, and a number hides that.

## Thin and duplicate pages

- Word count is a proxy. A 150-word contact page is fine; a 150-word service page is not.
- For each thin page decide: **improve** (it has demand and a purpose), **merge** into a
  stronger page with a 301, or **remove** (`noindex` or 410).
- `duplicate_content` lists page pairs sharing over 80% of their text. Location and service
  pages built from one template are the usual cause (see `seo-pages` for the quality gates).

## Content brief

When asked what to write, produce:

- Target query, the searcher's goal, and the page type that fits (guide, service page,
  comparison, FAQ).
- The one-sentence answer the page opens with.
- Outline: H2s as the questions a reader asks, in the order they ask them.
- Facts the writer must supply from the business (prices, timings, examples, photos).
  List them as questions; never fill them in yourself.
- Internal links in and out, with anchor text.
- Schema type to use (see `seo-schema`).
- What would make this page better than what already ranks.

Length follows from the outline, not the other way round. Do not prescribe a word count
target to hit.

## Refreshing

A page worth refreshing has impressions but falling clicks or position (from Search
Console). Update facts, prices, dates and screenshots; add what searchers now ask; remove
what is stale; change `dateModified` only when the content really changed.

## Writing rules

- Open each section with the answer, then explain.
- Concrete over abstract: numbers, names, steps, examples.
- No claims the business cannot back: "best", health benefits, guarantees.
- Write it for the reader. Text that reads as machine-produced filler is a quality problem
  whoever wrote it; publishing unreviewed generated pages at scale is against Google's
  spam policies.
