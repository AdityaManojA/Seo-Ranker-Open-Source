---
name: seo-links
description: Internal linking and backlinks - link structure, orphan pages, anchor text, broken links, earning links and mentions, digital PR, judging backlink quality, disavow. Use for "internal linking", "backlinks", "link building", "broken links", "orphan pages", "toxic links", "digital PR".
---

# Links

## Internal links (fully measurable)

`python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url> --max-pages 200 --out seo-out`

| Check | Meaning |
|---|---|
| `broken_links` | Internal links to 4xx/5xx URLs, with the page they are on |
| `orphan_pages` | URLs in the sitemap that no crawled page links to (needs a complete crawl) |
| `internal_links` | Pages linking to fewer than three others |
| `anchor_text` | Share of generic anchors ("click here", "read more") |
| `redirect_chain` | Links pointing at URLs that redirect |

Building the structure:

- Every important page reachable within three clicks of the home page.
- Hub pages (a service category, a topic) link to each of their detail pages; each detail
  page links back to the hub and to its siblings.
- Link from the pages with the most authority and traffic to the pages that need to rank.
- Anchor text names the target, and differs between source pages.
- Breadcrumbs on every inner page, with `BreadcrumbList` markup.
- Fix broken links at the source; redirect removed pages to the closest equivalent.

## Backlinks (needs outside data)

The tool has no backlink index. Sources: Search Console's Links report (free, the site's
own data), Bing Webmaster Tools, or a paid index the user subscribes to. Without one of
these, say that backlinks were not assessed. Do not estimate referring-domain counts or
"authority" scores.

Reading a link profile:

- Count **referring domains**, not links. Relevance and real editorial placement matter
  more than any third-party score.
- A natural profile is mostly brand names and bare URLs. A profile dominated by exact
  keyword anchors is a risk signal.
- Sudden spikes from unrelated or foreign-language sites are usually spam, and usually
  ignored by Google without any action.

## Earning links and mentions

What works, especially for a local or small business:

- **Local and industry sources:** chamber of commerce, trade associations, suppliers and
  stockists ("where to buy"), neighbouring businesses, event and venue pages.
- **Local press and bloggers:** a real story (an opening, a milestone, something unusual),
  sent to a named journalist.
- **Sponsorships and community**: clubs, schools, charities, meetups that list supporters.
- **Something worth citing:** original data, a price guide, a calculator, a detailed
  how-to, good photography offered with credit.
- **Unlinked mentions:** search for the brand name, and ask sites that mention it without
  a link to add one.
- **Reclaim:** links pointing at dead URLs on the site get a 301 to the right page.

Draft outreach for the user to send from their own address; do not send it yourself.
Mentions without links still count toward how assistants and Google understand an entity.

## Do not

Buy links, trade them in bulk, use private blog networks, mass directory or comment
submissions, or publish paid posts without `rel="sponsored"`. These violate Google's link
spam policies and the gain, if any, is temporary.

## Disavow

Rarely needed. Use it only when the site has a manual action for unnatural links, or a
history of bought links it cannot get removed. Disavowing ordinary spam does nothing
useful and a wrong file can hurt. If it is warranted, list domains (`domain:example.com`)
in a plain text file for the user to upload in Search Console themselves.
