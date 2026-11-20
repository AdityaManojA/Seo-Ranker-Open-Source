---
name: seo-performance
description: Page speed and Core Web Vitals - LCP, INP, CLS, render-blocking resources, fonts, images, third-party scripts, caching. Use for "site is slow", "Core Web Vitals", "improve LCP", "PageSpeed score", "Lighthouse".
---

# Performance

## Measure

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url> --psi --out seo-out
```

`--psi` calls PageSpeed Insights. Set `PAGESPEED_API_KEY` (a free Google API key) to avoid
rate limits. Two different things come back:

- `core_web_vitals`: **field data**, real Chrome users over 28 days, at the 75th
  percentile. This is what Google uses. Sites with little traffic have none; the check is
  then `na`, not a pass.
- `lab_performance`: one simulated Lighthouse run on a throttled phone. Useful for
  diagnosis, noisy run to run, and not a ranking input.

Without `--psi` only proxies are checked (`response_time`, `html_size`, `render_blocking`,
`compression`, `third_party`) and the category's weight is reduced. Never report those as
"Core Web Vitals pass".

## Thresholds (75th percentile)

| Metric | Good | Poor | Measures |
|---|---|---|---|
| LCP | 2.5 s or less | over 4.0 s | When the largest element appears |
| INP | 200 ms or less | over 500 ms | Delay after a tap or click |
| CLS | 0.1 or less | over 0.25 | Unexpected layout movement |

Those are the only three Core Web Vitals. TTFB and FCP are diagnostics.

## Fixes, by metric

**LCP**
- Find the LCP element (PageSpeed names it). If it is an image: serve it in WebP or AVIF at
  the displayed size, preload it with `fetchpriority="high"`, never lazy-load it.
- Fonts: `preconnect`, `font-display: swap`, self-host or load the stylesheet non-blocking.
- Remove render-blocking scripts from `<head>`: `defer`, `async` or `type="module"`.
- Inline the small CSS needed for the first screen; load the rest afterwards.
- Cut server time: cache HTML at the CDN, avoid client-side data fetches before first paint.
- In single-page apps, do not block first paint on a database or auth SDK: load it lazily.

**INP**
- Break up long JavaScript tasks; defer work that is not needed for the interaction.
- Ship less JavaScript: code-split routes, drop unused libraries.
- Third-party tags (chat, analytics, pixels) are frequent offenders: load them after
  interaction or remove them.

**CLS**
- `width` and `height` on every image, video and iframe (`image_dimensions` check).
- Reserve space for banners, embeds and anything injected late.
- Avoid inserting content above what the user is reading.

**Everything**
- Compression on (brotli or gzip).
- Cache headers: hashed assets one year `immutable`; HTML `no-cache` so deploys show up.
- Images: responsive `srcset`, lazy-load below the fold.
- Speculation Rules can prefetch likely next pages on sites with clear paths.

## Report

State field data and lab data separately, with the date. Name the LCP element. Order
fixes by expected gain, and re-measure after each deploy: field data takes up to 28 days
to reflect a change, lab data shows it at once.
