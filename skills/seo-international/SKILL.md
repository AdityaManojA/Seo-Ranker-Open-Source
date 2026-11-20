---
name: seo-international
description: International and multilingual SEO - hreflang, language and country targeting, URL structure for multiple markets, translation quality, regional search engines. Use for "hreflang", "multilingual site", "target another country", "international SEO", "site in Hindi and English".
---

# International and multilingual

## Check

`python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url> --max-pages 200` runs `hreflang`
(valid codes, absolute URLs, self-reference, `x-default`) and `hreflang_reciprocal` (every
alternate links back) when a page carries hreflang annotations. `lang` checks the
`<html lang>` attribute.

## Decide the structure

| Option | Example | Use when |
|---|---|---|
| Subfolders | `site.com/hi/`, `site.com/en-gb/` | Default. One domain keeps authority together |
| Subdomains | `de.site.com` | Separate teams or infrastructure per market |
| Country domains | `site.de` | Strong local presence, budget to build each domain |

Do not use URL parameters or cookies to switch language: each language needs its own
crawlable URL. Do not redirect by IP address; show a banner suggesting the other version
instead, and let crawlers reach every version.

## hreflang rules

- Language first, optional region second: `en`, `en-IN`, `hi-IN`, `pt-BR`. Language is
  ISO 639-1, region is ISO 3166-1 alpha-2 (`en-UK` is wrong: use `en-GB`).
- Every version lists **all** versions including itself, and every listed page lists them
  back. One-way annotations are ignored.
- `x-default` names the fallback for everyone else.
- URLs are absolute and are the canonical URLs. A page's canonical must point to itself,
  not to another language.
- Put the annotations in `<head>`, HTTP headers, or the sitemap: one method, kept in sync.
- A single-language, single-country site does not need hreflang. A self-referencing tag
  plus `x-default` is harmless; nothing more is gained.

## Content

- Translate fully, by someone fluent: titles, descriptions, alt text, schema, URLs where
  sensible. Unreviewed machine translation published at scale is thin content.
- Localise, not just translate: currency, units, phone formats, addresses, examples,
  payment methods, legal pages.
- Keyword research per language. People do not search for the literal translation, and in
  many markets they search in a mix of languages or in transliteration.
- `inLanguage` in schema, and a visible language switcher linking the equivalent page.

## Other engines

- **Bing** (also behind Copilot and ChatGPT search): Bing Webmaster Tools, IndexNow.
- **Yandex** (Russia), **Baidu** (China), **Naver** (South Korea), **Seznam** (Czechia):
  each has its own webmaster tools; Baidu and Naver favour locally hosted, local-language
  sites. Flag these as specialist work if they are the main market.

## Multi-location, one language

Many "international" questions are really multi-location. Separate location pages with
their own `LocalBusiness` schema and business profiles are the answer: see `seo-local` and
`seo-pages`.
