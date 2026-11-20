---
name: seo-onpage
description: On-page SEO - title tags, meta descriptions, H1 and heading structure, URL slugs, internal anchor text, duplicate titles. Use for "write my title tags", "meta descriptions", "optimise this page", "heading structure", "on-page SEO".
---

# On-page SEO

Measure with `python "${CLAUDE_PLUGIN_ROOT}/run.py" page <url>` (one page) or `audit`
(whole site; see `unique_titles` and `unique_descriptions`).

## Targets

| Element | Target | Notes |
|---|---|---|
| Title | 15-60 characters, unique | Topic first, brand last. Google rewrites titles that are stuffed, vague or do not match the page |
| Meta description | 70-160 characters, unique | Not a ranking factor; it is the advert. State what the page offers and one concrete detail |
| H1 | Exactly one | Names the page topic in the visitor's words. Need not equal the title |
| Headings | No skipped levels | H2 for sections, H3 inside them. Do not pick heading levels for font size |
| URL | Short, lowercase, hyphens | Changing a live URL needs a 301 and is rarely worth it for cosmetics |
| Internal links | 3+ per page | Anchor text names the target page |

## Writing titles and descriptions

1. Read the page first. The title describes what is there, not what you wish ranked.
2. One primary topic per page. If two pages would get the same title, they are competing:
   merge them or separate their topics (see `seo-keywords`).
3. Pattern for a local service: `<Service> in <City> | <Brand>`. For a product:
   `<Product name> - <key attribute> | <Brand>`. For an article: the claim or question.
4. No superlatives the page cannot support ("best", "#1", "cheapest"). No keyword lists.
5. Descriptions: one sentence on what the visitor gets, one concrete fact (price, hours,
   delivery time, number of items), no call to action longer than three words.

Present rewrites as a table: URL, current, proposed, character count. Flag any proposed
title over 60 characters yourself rather than leaving it to be truncated.

## Internal anchor text

- Each link's text should tell a reader where it goes. Replace "click here" and "read more".
- Vary the wording between source pages. The same exact-match anchor on every page reads as
  manipulation; a short matrix of `from -> to -> anchor` keeps them distinct (the `pages`
  generator takes exactly this, as `anchors`).
- Link from pages that have authority (home, popular posts) to pages that need it.

## Do not

- Stuff keywords into titles, alt text or footers.
- Add a `keywords` meta tag expecting an effect: major engines ignore it.
- Write text for crawlers that users cannot see.
