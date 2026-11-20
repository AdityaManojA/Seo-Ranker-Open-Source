---
name: seo-media
description: Image SEO and video / YouTube SEO - alt text, formats and sizing, image sitemaps, video schema, YouTube titles, descriptions, chapters, thumbnails and channel setup for a business. Use for "image SEO", "alt text", "optimise images", "YouTube SEO", "video titles", "rank videos", "YouTube for my business".
---

# Images and video

## Images

Measure with `python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url>`: checks `image_alt`,
`image_dimensions`, `image_lazy`, `image_formats`.

- **Alt text** says what the image shows, for someone who cannot see it: "Seeded sourdough
  loaf on the counter at Harbour Lane Bakery", not "bread best bakery kochi". Decorative
  images get `alt=""`. Write alt text from the image itself; if you cannot see the image,
  ask rather than guess.
- **File names** in words: `seeded-sourdough-loaf.webp`.
- **Format and size**: WebP or AVIF, exported at the sizes displayed, with `srcset` and
  `sizes`. A 160 px thumbnail should not download a 2000 px photo.
- **Dimensions**: `width` and `height` attributes on every image.
- **Loading**: `loading="lazy"` below the fold; the main image is preloaded instead.
- **Own photos** of the real place, people and products beat stock for users and for
  local relevance. Add them to the business profile too.
- **Social image**: one 1200x630 `og:image` per important page.
- Images that matter for search should be `<img>` elements, not CSS backgrounds, and
  referenced in JSON-LD (`image`) where a type calls for it.

## Video on the site

- Host on YouTube or similar and embed, unless there is a reason to self-host.
- One main video per page, near the top, with surrounding text on the same topic.
- `VideoObject` schema: `name`, `description`, `thumbnailUrl`, `uploadDate`, `duration`,
  `embedUrl`.
- Lazy-load embeds (a thumbnail that loads the player on click) to protect page speed.
- A transcript on the page makes the content readable to crawlers and assistants.

## YouTube for a business

YouTube is a search engine in its own right and a source assistants draw on.

**Channel:** real name, description stating what the business does and where, the same
address and phone as everywhere else, link to the site, the channel listed in `sameAs`.

**What to film** (a phone is enough): answers to the questions customers ask, how the
work is done, before and after, a walk through the premises, staff introductions,
customer stories with consent. Real footage of the business outperforms slideshows of
stock clips; mass-produced, near-identical generated videos add little and fall under
YouTube's rules on repetitive content.

**Each video:**
- Title: the question or result, in the viewer's words, under about 60 characters.
- Description: the first two lines summarise the answer; then details, links, address and
  phone for a local business, and timestamps.
- Chapters: timestamps from `0:00` with a label each.
- Thumbnail: one clear image, few words, readable on a phone.
- Captions: upload or correct them; auto-captions get names and prices wrong.
- End screen and pinned comment pointing to the next step.

Draft titles, descriptions and chapter lists from a transcript or outline the user gives
you. Do not invent what a video contains.

**Tie it together:** embed the video on the matching page, add it to the business
profile, and share it on the social profiles.

**Measure** in YouTube Studio: impressions click-through rate (title and thumbnail),
average view duration (content), and traffic sources.
