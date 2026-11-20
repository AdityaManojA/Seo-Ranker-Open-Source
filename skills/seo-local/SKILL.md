---
name: seo-local
description: Local SEO - Google Business Profile optimisation and posting, map pack ranking, NAP consistency, citations and directories, local landing pages, LocalBusiness schema. Use for "rank on Google Maps", "Google Business Profile", "GBP", "local SEO", "map pack", "citations", "NAP", "near me searches", "JustDial listing".
---

# Local SEO

Local ranking comes from three things: **relevance** (does the profile match the search),
**distance** (how near the searcher is), and **prominence** (reviews, links, mentions,
how well known the business is). Distance cannot be changed. Work on the other two.

## 1. Business profile (most of the result)

The tool cannot read a Google Business Profile. Ask the user for the profile link or
screenshots and go through this list:

- **Verified**, one profile per location, no duplicates.
- **Name** is the real-world name. Adding keywords or a city to it is against Google's
  guidelines and risks suspension.
- **Primary category** is the most specific true one; add secondary categories that apply.
  This is the strongest relevance field.
- **Address or service area** correct; pin on the actual entrance.
- **Hours**, including special and holiday hours, kept current.
- **Phone and website** match the site exactly.
- **Services or products/menu** filled in with descriptions and prices.
- **Description**: what the business does and for whom, in plain words.
- **Photos**: own, recent, of the exterior, interior, team, work and products. Add new ones
  regularly.
- **Attributes** that apply (payments, accessibility, amenities).
- **Posts**: offers, events and updates. A weekly post shows the profile is tended; write
  about real things (a new item, a holiday schedule), never filler.
- **Reviews**: see `seo-reviews`. **Messages and Q&A**: answer them.

Draft posts, descriptions and service text for the user to publish. Publishing to a
profile is the owner's action.

## 2. The website's part

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" audit <url> --local yes --out seo-out
```

Checks: `local_schema` (address, phone, coordinates, hours), `nap_visible` (schema matches
the visible page), `tel_link`, `map_link`, `geo_precision`. Generate the schema with
`schema --generate business.json`. Beyond the checks:

- Name, address and phone in the footer of every page, as text.
- A page per real location and per main service (see `seo-pages`), with directions,
  landmarks, parking, hours and local photos.
- Link the **exact** map listing. A link that opens the mall or the street instead of the
  business sends the wrong signal.

## 3. NAP consistency and citations

One canonical form of name, address and phone, identical everywhere.

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" local citations business.json --out citations.csv
python "${CLAUDE_PLUGIN_ROOT}/run.py" local nap business.json --urls listings.txt
```

`citations` writes a tracking sheet of directories in priority order (map platforms and
data sources first, then country directories such as Justdial and IndiaMART for India,
then the rest) with the exact NAP to paste. Add the directories of the business's own
industry and city: those usually matter most. `nap` fetches each listing URL and reports
which of name, phone, street, city and postcode do not match. Many directories block
scripts; check those by hand.

Do the top tier properly, fix or remove duplicates, and stop. Hundreds of low-quality
listings add nothing. Creating listings means creating accounts: the owner does that or
approves it.

## 4. Prominence

Reviews (volume, recency, replies), links and mentions from local sources (press,
suppliers, associations, events, sponsorships), and the site's own organic strength.

## 5. Measure

- **Rank grid:** `seo-geogrid` shows rank across the area rather than from one spot.
- **Profile insights:** searches, calls, direction requests, website clicks.
- **Search Console:** queries containing the city or "near me".

## Do not

- Create profiles at addresses where the business is not, or virtual-office listings.
- Stuff the business name. Buy reviews. Review-gate (see `seo-reviews`).
- Promise a map position: proximity alone means rank differs street by street.
