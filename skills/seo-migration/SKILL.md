---
name: seo-migration
description: Site migrations without losing rankings - redesigns, URL restructures, domain changes, HTTP to HTTPS, platform moves. Covers the redirect map, pre-launch checks and post-launch monitoring. Use for "site redesign SEO", "changing domain", "moving to Shopify/WordPress/Next.js", "redirect map", "traffic dropped after relaunch".
---

# Migration

Most ranking losses after a relaunch come from missing redirects, a leftover `noindex` or
robots block from staging, or content that was dropped. All three are preventable.

## Before

1. **Snapshot the old site.**

   ```
   python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <old-url> --max-pages 500 --out seo-before
   ```

   Keep `audit.json`: its `pages` list is the URL inventory with titles and word counts.
   Add every URL from the old sitemap, from Search Console (Pages and Links reports) and
   from analytics landing pages. Old URLs that still get traffic or links are often not
   linked on the site any more.
2. **Redirect map.** A table of `old URL -> new URL`, one row per old URL:
   - Same content: 301 to its exact new URL.
   - Merged content: 301 to the page that now covers it.
   - Removed with no equivalent: 404 or 410. Do not send everything to the home page:
     Google treats that as a soft 404.
   - Rule-based redirects where the pattern is regular; explicit rows for the rest.
   - One hop only: update old redirects to point straight at the final URL.
3. **Carry over** titles, descriptions, headings, body content, structured data,
   canonical tags, hreflang, internal links, image alt text and the analytics and Search
   Console verification.
4. **Do not change everything at once** if it can be avoided. Design, URLs, content and
   domain moved together make any drop impossible to diagnose.

## Staging

Audit staging with `--allow-private` if needed. It must be blocked from indexing by
password, not by robots.txt or `noindex` that could ship to production.

## Launch day

- Robots.txt and meta robots are the production versions.
- Spot-check twenty redirects across page types, including one with a query string and one
  with a trailing slash.
- New sitemap live and submitted in Search Console and Bing Webmaster Tools; the old
  sitemap submitted too for a few weeks so the redirects are crawled.
- Domain change: use Search Console's Change of Address tool, and keep the old domain
  registered and redirecting for at least a year.
- Run the audit on the new site and compare:

  ```
  python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <new-url> --max-pages 500 --out seo-after
  python "${CLAUDE_PLUGIN_ROOT}/run.py" drift compare seo-before/audit.json seo-after/audit.json
  ```

  `pages_removed` lists old URLs the new crawl did not find: each needs a redirect or a
  decision. `pages_changed` shows lost titles and large drops in word count.
- IndexNow for the new URLs if Bing matters.

## After

- Daily for two weeks, then weekly: Search Console Pages report (404s, "Page with
  redirect", "Excluded by noindex"), crawl stats, and clicks by page.
- Fix 404s that have links or traffic as they appear.
- Update the links you control: business profile, social profiles, directories, email
  signatures, ads.
- Some fluctuation for a few weeks is normal. A steady decline is not: look for missing
  redirects, lost content and blocked resources first.

## Traffic already dropped

Work backwards: what changed and when (deploy log), compare an archived copy of the old
pages with the new ones, check robots.txt, `noindex`, canonicals and redirects for the
pages that lost the most clicks, and restore what was removed.
