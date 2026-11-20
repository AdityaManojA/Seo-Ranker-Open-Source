---
name: seo-geogrid
description: Local rank grid (geo-grid heatmap) - measure where a business ranks in map results from many points across its area, render the heatmap, and compare runs over time. Use for "rank heatmap", "geo grid", "where do I rank across the city", "local rank tracking", "map pack visibility".
---

# Local rank grid

Map rankings change with the searcher's location, so one rank number is meaningless. A
grid of search points over the service area shows where the business is visible.

## 1. Plan the grid

Get the business's coordinates (from its map listing) and the keyword customers use.

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" geogrid plan --lat 9.96581 --lng 76.24213 --size 7 --spacing-km 1 --keyword "bakery" --out grid.csv
```

`--size 7` gives 49 points. Choose spacing to cover the real service area: 0.5 km for a
dense city shop, 1-2 km for most businesses, 3-5 km for a service-area business. The CSV
has `row,col,lat,lng,rank,check_url`; row 0 is the northern edge.

## 2. Fill in ranks

Three ways, in order of effort:

- **Places API (official):** set `GOOGLE_MAPS_API_KEY` and run

  ```
  python "${CLAUDE_PLUGIN_ROOT}/run.py" geogrid fetch grid.csv --keyword "bakery" --business "Harbour Lane Bakery" --spacing-km 1
  ```

  (or `--place-id`). One Text Search request per point, billed by Google to the user's
  key: tell them the number of requests before running. The API's ordering is a close
  proxy for the Maps app, not identical to it. Say so in the report.
- **A rank-tracking service** the user already pays for: export its ranks into the `rank`
  column.
- **By hand**, for a small grid: open each `check_url`, find the business, type its
  position. Use a private window; results still lean toward the device's own location, so
  this is the least accurate method.

Leave `rank` blank for a point not yet checked. Enter 0 when the business is not in the
top 20.

Do not scrape Google Maps or Search result pages with a script: it is against their terms
and the results are unreliable.

## 3. Render

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" geogrid render grid.csv --keyword "bakery"
```

Writes `grid.html` (the heatmap) and prints:

- **SoLV** (share of local voice): percentage of points where the business is in the top 3.
- **ATRP**: average rank over all points, counting "not found" as 21.
- **ARP**: average rank over the points where it was found.
- **Found**: points in the top 20.

## 4. Read it

- Strong near the business and fading outward is normal: that is proximity.
- A weak patch in one direction usually means a stronger competitor there. Look up who
  ranks at those points and compare their category, reviews and profile.
- Weak everywhere, including at the door: a relevance problem. Check the primary category,
  the services listed and whether the keyword matches what the business is.
- Not found anywhere: check that the profile is verified, not suspended and not a
  duplicate.

## 5. Track

Re-run monthly with the same grid and keyword, keep each CSV, and compare:

```
python "${CLAUDE_PLUGIN_ROOT}/run.py" geogrid compare grid-2026-10.csv grid-2026-11.csv
```

Run one grid per keyword that matters, three to five at most. Report the change in SoLV
and ATRP with the dates, and do not attribute a change to one action unless nothing else
changed.
