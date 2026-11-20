---
name: seo-geo
description: AI search visibility (GEO / AEO) - being found and cited by ChatGPT, Claude, Perplexity, Gemini, Copilot and Google AI Overviews. Covers AI crawler access, llms.txt, citable passages, entity clarity and brand presence. Use for "get cited by ChatGPT", "AI search", "GEO", "AI Overviews", "llms.txt", "should I block GPTBot", "AI visibility".
---

# AI search (GEO)

An assistant can only cite a page it can fetch, read without JavaScript, and quote a
self-contained passage from, about an entity it can identify. Work in that order.

## 1. Can the bots reach the site?

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" robots <url>
```

Each AI crawler is listed with its operator and purpose:

- **training** (GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot): collects
  data to train models. Blocking these is a business decision and does not remove the site
  from AI answers.
- **search** (OAI-SearchBot, Claude-SearchBot, PerplexityBot): builds the index answers are
  drawn from. Block these and the site cannot be cited.
- **user** (ChatGPT-User, Claude-User, Perplexity-User): fetches a page live when a person
  asks. Block these and the assistant cannot open the link.

Report training and search access separately; never merge them into "AI bots blocked".
Google AI Overviews and AI Mode use Googlebot: there is no separate switch short of
`nosnippet`. To write a file:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" robots --generate --sitemap <sitemap-url> [--block-training]
```

Also check the CDN: some block AI bots by default at the firewall, which robots.txt does
not show. Server logs settle it: `python "${CLAUDE_PLUGIN_ROOT}/run.py" logs access.log`.

## 2. Can they read it?

`audit` check `ssr_content`: content must be in the HTML response. `snippet_controls`:
`nosnippet` and `max-snippet:0` keep text out of answers.

## 3. Is there something worth quoting?

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" citability <url>
```

Each passage is scored 0-100 on six stated signals: answers first, stands alone, quotable
length (40-200 words), carries a checkable fact, sits under a question-style heading, no
filler. The page score is the mean of its best five passages. It is a writing checklist
with numbers on it, not a prediction of citations; say so when reporting it.

Rewrite weak passages like this:

- First sentence answers the heading's question outright, naming the subject (not "it").
- Add the specific: a price, a time, a quantity, a date, a named source.
- One idea per passage. Headings phrased as the question a person would ask.
- Add an "At a glance" list of confirmed facts near the top of important pages.
- Tables for comparisons, numbered lists for steps.

Never add a statistic or source that the user has not supplied.

## 4. Is the entity clear?

- Home page schema: `Organization`/`LocalBusiness` with `sameAs` links to every real
  profile (`audit` check `entity_node`).
- The same name, description and facts on the site, the business profile, social profiles
  and directories.
- Assistants lean on third-party sources. Where the business is discussed matters:
  reviews, directories, local press, industry sites, YouTube, Reddit and forums. List
  where the brand is and is not present; earning mentions is slow, real work (see
  `seo-links`). Wikipedia and Wikidata are only for subjects that meet their notability
  rules.

## 5. llms.txt

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" llms <url>              # validate
python "${CLAUDE_PLUGIN_ROOT}/run.py" llms <url> --generate   # draft from the site's own titles and descriptions
```

Be honest about it: llms.txt is a proposed convention, cheap to publish, and no major
assistant has confirmed using it for answers. It carries a small weight in the audit.
Its facts must match the schema and the pages exactly.

## 6. Measure

There is no free, reliable citation tracker. What can be done:

- Ask each assistant the questions customers ask, in a fresh session, and record whether
  the brand appears and which sources are cited. Answers vary run to run, so repeat and
  keep dates.
- Analytics: referral traffic from `chatgpt.com`, `perplexity.ai`, `gemini.google.com`,
  `copilot.microsoft.com`, `claude.ai`.
- Server logs: visits from the `user` and `search` bots.

## Platform notes

- **Google AI Overviews / AI Mode:** drawn from Google's index. Ordinary SEO is the entry
  ticket.
- **ChatGPT search and Copilot:** rely heavily on Bing's index. Verify the site in Bing
  Webmaster Tools, submit the sitemap, use IndexNow.
- **Perplexity:** fetches live and favours fresh, well-sourced pages.
- **Gemini:** uses Google's index and knowledge graph; the business profile and YouTube
  feed it.
- **Claude:** uses web search plus live fetch through `Claude-User`.

These are general tendencies. Do not quote percentage shares for any of them.
