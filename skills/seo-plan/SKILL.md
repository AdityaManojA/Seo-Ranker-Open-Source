---
name: seo-plan
description: SEO strategy and roadmap for a business - goals, priorities by business type (local, e-commerce, SaaS, publisher, service, agency), a 30/60/90-day plan, effort and expected effect. Use for "SEO strategy", "SEO plan", "where do I start with SEO", "SEO roadmap", "what should I prioritise".
---

# SEO plan

## Gather

1. What the business sells, to whom, where, and what a customer is worth.
2. The goal in business terms: calls, bookings, orders, leads, sign-ups.
3. An audit: `python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url> --out seo-out`.
4. Whatever exists of Search Console, analytics and the business profile.
5. Who can do the work, and how many hours a week.

If the user cannot answer 1 and 2, ask before planning: a plan without a goal is a list
of chores.

## Priorities by business type

| Type | Where the result comes from first |
|---|---|
| Local business (shop, clinic, restaurant, trades) | Business profile, reviews, NAP consistency, a page per service and location, LocalBusiness schema |
| E-commerce | Crawlable category structure, product data and schema, duplicate control, Merchant Center, page speed |
| SaaS / B2B | Pages for each use case, comparison and alternative pages, documentation, original data, brand mentions |
| Publisher / blog | Topic depth, author credibility, freshness, internal linking, page experience |
| Professional services | Service pages by problem, proof (cases, credentials), local presence in each office city |
| Agency running many sites | One repeatable audit, a shared checklist, monthly drift and reporting per client |

## Order of work

Always the same sequence, because each layer depends on the one before:

1. **Can it be crawled and indexed?** Fix anything in the audit's technical category that
   blocks pages (`seo-technical`).
2. **Is the business identifiable?** Entity schema, consistent facts, business profile,
   key profiles claimed (`seo-schema`, `seo-local`).
3. **Is there a page for each thing customers search for?** Keyword map, then create or
   improve pages (`seo-keywords`, `seo-content`, `seo-pages`).
4. **Is each page the best answer?** Content quality, on-page, citable passages
   (`seo-onpage`, `seo-geo`).
5. **Does anyone vouch for it?** Reviews, links, mentions (`seo-reviews`, `seo-links`).
6. **Is it fast and is it holding?** Performance and monitoring (`seo-performance`,
   `seo-monitor`).

## The plan

Deliver a table the user can work from:

| When | Task | Why (evidence) | Owner | Effort | How we know it worked |
|---|---|---|---|---|---|

- **Days 1-30:** blockers and quick wins from the audit; business profile complete;
  tracking in place (Search Console, analytics, a baseline audit and rank grid).
- **Days 31-60:** the pages the keyword map calls for; schema; review requests running.
- **Days 61-90:** content depth, links and mentions, performance, first full report.

Keep it to what the available hours can deliver. Ten finished tasks beat forty listed ones.

## Expectations

Say these plainly:

- Technical fixes show in days to weeks; new pages in weeks to months; authority in months.
- A new domain competing against established ones takes longer, and specific, local or
  long-tail queries come first.
- No ranking or traffic number can be promised. State what each task changes and how it
  will be measured.
- Paid search and SEO answer different timelines; if the user needs customers this month,
  say that SEO alone will not provide that.
