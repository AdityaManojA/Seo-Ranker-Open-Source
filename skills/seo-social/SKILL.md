---
name: seo-social
description: Social signals for search - Open Graph and Twitter card previews, social profile setup and consistency, sameAs links, turning one update into posts for Google Business Profile, Facebook, Instagram and LinkedIn. Use for "link preview is broken", "Open Graph", "social media and SEO", "cross-post my updates", "social profiles".
---

# Social

Social posts are not a direct ranking factor. They matter for search in three ways: link
previews decide whether shared links get clicked, profiles confirm who the business is,
and visibility earns the mentions and links that do count.

## Link previews

`python "${CLAUDE_PLUGIN_ROOT}/run.py" page <url>` checks `open_graph` and `twitter_card`.
Every shareable page needs:

```html
<meta property="og:type" content="website">
<meta property="og:site_name" content="Brand">
<meta property="og:title" content="Page title, written for a feed">
<meta property="og:description" content="One or two sentences.">
<meta property="og:url" content="https://site/page/">
<meta property="og:image" content="https://site/og/page.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="What the image shows">
<meta name="twitter:card" content="summary_large_image">
```

- Image: 1200x630, absolute URL, under about 1 MB, text large enough to read small.
- The tags must be in the server's HTML. Preview fetchers do not run JavaScript, so a
  single-page app needs them in each route's static HTML.
- WhatsApp, LinkedIn and Facebook cache previews. After a change, refresh through
  Facebook's Sharing Debugger and LinkedIn's Post Inspector.

## Profiles as entity signals

- Claim the brand name on the platforms customers use, even if posting only happens on one.
- Same name, logo, description, address, phone and website on each.
- Link every profile from the site and list them in the organisation schema's `sameAs`
  (`audit` check `entity_node` wants at least two).
- Link back from each profile to the site.

## One update, every channel

A business rarely has time for separate content per platform. Take one real update (a new
product, an offer, an event, a finished job, a customer story) and produce:

| Channel | Shape |
|---|---|
| Google Business Profile post | Up to about 1,500 characters, the point in the first sentence, one photo, a button (Call, Book, Learn more) |
| Facebook | Two or three short paragraphs, photo or video, link |
| Instagram | Photo or reel first; caption opens with the hook; location tag; a few specific hashtags |
| LinkedIn | For B2B or hiring: what happened and why it matters to customers or peers |
| WhatsApp status or channel | One line and the image |

Draft all versions from facts the user provides and hand them over for posting. Do not
invent offers, dates or prices, and do not post on the user's behalf unless they
explicitly ask and the tools to do so are connected.

Keep a simple calendar: date, update, channels, link, result. Consistency matters more
than volume: one real post a week beats daily filler.

## Measure

Profile insights on each platform; referral traffic by network in analytics; UTM
parameters on links from posts (`?utm_source=instagram&utm_medium=social`), on a URL whose
canonical tag points to the clean version.
