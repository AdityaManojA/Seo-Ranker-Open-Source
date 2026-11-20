"""Local rank grid ("geo-grid"): where a business ranks in map results from each point
of a grid laid over its service area.

Three steps, each usable on its own:
  plan     lay out the grid and write a CSV of points (with a Maps search link per point)
  fetch    fill in ranks through the Google Places API (optional, needs GOOGLE_MAPS_API_KEY)
  render   turn a CSV with a `rank` column into a heatmap page and summary metrics
  compare  diff two filled CSVs

Ranks can come from anywhere: `fetch`, a paid rank API, or checking by hand. The CSV is
the contract: columns row,col,lat,lng,rank (rank blank or 0 = not found in the top 20).
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys
from html import escape
from pathlib import Path
from urllib.parse import quote_plus

from .fetch import fetch

NOT_FOUND = 21
BANDS = [(3, "#1a7f4b", "1-3"), (7, "#6aa84f", "4-7"), (13, "#d99a00", "8-13"), (20, "#d2691e", "14-20"), (999, "#b33a3a", "20+")]


def plan(lat: float, lng: float, size: int = 7, spacing_km: float = 1.0, keyword: str = "") -> list:
    """size x size points centred on (lat, lng), spacing_km apart."""
    half = (size - 1) / 2
    dlat = spacing_km / 110.574
    dlng = spacing_km / (111.320 * math.cos(math.radians(lat)))
    points = []
    for r in range(size):
        for c in range(size):
            plat, plng = lat + (half - r) * dlat, lng + (c - half) * dlng
            points.append({"row": r, "col": c, "lat": round(plat, 6), "lng": round(plng, 6), "rank": "",
                           "check_url": f"https://www.google.com/maps/search/{quote_plus(keyword)}/@{plat:.6f},{plng:.6f},15z" if keyword else ""})
    return points


def write_csv(points: list, path: str):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["row", "col", "lat", "lng", "rank", "check_url"], extrasaction="ignore")
        w.writeheader()
        w.writerows(points)


def read_csv(path: str) -> list:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["row"], r["col"] = int(r["row"]), int(r["col"])
        raw = (r.get("rank") or "").strip()
        r["measured"] = raw != "" and raw.lower() not in ("?", "na", "n/a")
        r["rank"] = (int(float(raw)) or NOT_FOUND) if r["measured"] and raw.replace(".", "").isdigit() else NOT_FOUND
    return rows


def stats(points: list) -> dict:
    """ARP: average rank over points where the business appears. ATRP: average over every
    measured point, counting not-found as 21. SoLV: share of points in the top 3."""
    m = [p for p in points if p.get("measured", True)]
    if not m:
        return {"points": len(points), "measured": 0}
    found = [p["rank"] for p in m if p["rank"] <= 20]
    return {"points": len(points), "measured": len(m), "found": len(found),
            "arp": round(sum(found) / len(found), 2) if found else None,
            "atrp": round(sum(min(p["rank"], NOT_FOUND) for p in m) / len(m), 2),
            "solv": round(100 * sum(1 for p in m if p["rank"] <= 3) / len(m), 1),
            "top10": round(100 * sum(1 for p in m if p["rank"] <= 10) / len(m), 1),
            "best": min(p["rank"] for p in m), "worst": max(p["rank"] for p in m)}


def _colour(rank: int) -> str:
    return next(c for limit, c, _ in BANDS if rank <= limit)


def render(points: list, title: str = "Local rank grid") -> str:
    s = stats(points)
    size_r, size_c = max(p["row"] for p in points) + 1, max(p["col"] for p in points) + 1
    cells = {(p["row"], p["col"]): p for p in points}
    grid = []
    for r in range(size_r):
        for c in range(size_c):
            p = cells.get((r, c))
            if not p or not p.get("measured", True):
                grid.append("<div class='c na' title='not measured'>?</div>")
            else:
                label = str(p["rank"]) if p["rank"] <= 20 else "20+"
                grid.append(f"<div class='c' style='background:{_colour(p['rank'])}' title='{p['lat']}, {p['lng']}'>{label}</div>")
    legend = "".join(f"<span><i style='background:{c}'></i>{escape(l)}</span>" for _, c, l in BANDS)
    metric = lambda name, value, hint: f"<div class='m'><b>{value}</b><span>{name}</span><small>{hint}</small></div>"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>{escape(title)}</title><style>
body{{margin:0;font:16px/1.5 system-ui,sans-serif;background:#f7f7f5;color:#1a1a18}}main{{max-width:760px;margin:0 auto;padding:28px 16px}}
h1{{font-size:1.4rem;margin:0 0 16px}}.g{{display:grid;grid-template-columns:repeat({size_c},1fr);gap:6px;max-width:560px}}
.c{{aspect-ratio:1;border-radius:50%;display:grid;place-items:center;color:#fff;font-weight:700;font-size:clamp(.7rem,2.6vw,1rem)}}.c.na{{background:#c9c9c2;color:#555}}
.ms{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:22px 0}}.m{{background:#fff;border:1px solid #e2e2dc;border-radius:10px;padding:10px 12px}}
.m b{{display:block;font-size:1.6rem}}.m span{{display:block;font-weight:600}}.m small{{color:#66665f}}.l{{display:flex;gap:14px;flex-wrap:wrap;margin-top:14px;font-size:.9rem}}
.l i{{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:5px;vertical-align:-1px}}
@media(prefers-color-scheme:dark){{body{{background:#141413;color:#ecece6}}.m{{background:#1e1e1c;border-color:#33332f}}.m small{{color:#a3a39a}}}}
</style></head><body><main><h1>{escape(title)}</h1>
<div class="g">{''.join(grid)}</div><div class="l">{legend}</div>
<div class="ms">{metric('SoLV', str(s.get('solv', '-')) + '%', 'points ranking in the top 3')}{metric('ATRP', s.get('atrp', '-'), 'average rank, all points')}{metric('ARP', s.get('arp') or '-', 'average rank where found')}{metric('Found', f"{s.get('found', 0)}/{s.get('measured', 0)}", 'points in the top 20')}</div>
<p>North is up. Each dot is one search location; the number is the rank in map results from that spot.</p>
</main></body></html>"""


def compare(before: list, after: list) -> dict:
    b = {(p["row"], p["col"]): p for p in before}
    moves = []
    for p in after:
        o = b.get((p["row"], p["col"]))
        if o and o.get("measured", True) and p.get("measured", True) and o["rank"] != p["rank"]:
            moves.append({"row": p["row"], "col": p["col"], "before": o["rank"], "after": p["rank"], "change": o["rank"] - p["rank"]})
    sb, sa = stats(before), stats(after)
    return {"before": sb, "after": sa, "improved": sum(1 for m in moves if m["change"] > 0),
            "declined": sum(1 for m in moves if m["change"] < 0),
            "solv_change": round(sa.get("solv", 0) - sb.get("solv", 0), 1), "atrp_change": round(sb.get("atrp", 0) - sa.get("atrp", 0), 2),
            "moves": sorted(moves, key=lambda m: m["change"])}


def places_rank(keyword: str, lat: float, lng: float, radius_m: int, api_key: str, business: str = "", place_id: str = "") -> int:
    """Rank of the business in a Places API (New) Text Search biased to one point.
    This is Google's official API, so it is allowed and stable, but its ordering is a
    close proxy for the Maps app, not a copy of it. Returns 21 when not in the top 20."""
    body = json.dumps({"textQuery": keyword, "pageSize": 20,
                       "locationBias": {"circle": {"center": {"latitude": lat, "longitude": lng}, "radius": radius_m}}}).encode()
    import urllib.request
    req = urllib.request.Request("https://places.googleapis.com/v1/places:searchText", data=body, method="POST", headers={
        "Content-Type": "application/json", "X-Goog-Api-Key": api_key, "X-Goog-FieldMask": "places.id,places.displayName"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        places = json.loads(resp.read()).get("places", [])
    return find_rank(places, business, place_id)


def find_rank(places: list, business: str = "", place_id: str = "") -> int:
    name = business.strip().lower()
    for i, p in enumerate(places, 1):
        if (place_id and p.get("id") == place_id) or (name and name in (p.get("displayName", {}).get("text", "")).lower()):
            return i
    return NOT_FOUND


def main(args):
    out = args.out
    if args.action == "plan":
        if args.lat is None or args.lng is None:
            raise SystemExit("plan needs --lat and --lng")
        points = plan(args.lat, args.lng, args.size, args.spacing_km, args.keyword)
        write_csv(points, out or "grid.csv")
        print(f"wrote {len(points)} points to {out or 'grid.csv'}. Fill in the rank column (blank = not in the top 20), then run: geogrid render {out or 'grid.csv'}", file=sys.stderr)
    elif args.action == "fetch":
        key = os.environ.get("GOOGLE_MAPS_API_KEY", "")
        if not key or not args.inputs or not args.keyword or not (args.business or args.place_id):
            raise SystemExit("fetch needs GOOGLE_MAPS_API_KEY in the environment, a grid CSV, --keyword, and --business or --place-id")
        points = read_csv(args.inputs[0])
        radius = int(max(500, args.spacing_km * 1000))
        for p in points:
            p["rank"] = places_rank(args.keyword, float(p["lat"]), float(p["lng"]), radius, key, args.business, args.place_id)
            print(f"  ({p['row']},{p['col']}) rank {p['rank']}", file=sys.stderr)
        write_csv(points, out or args.inputs[0])
    elif args.action == "render":
        if not args.inputs:
            raise SystemExit("render needs a grid CSV")
        points = read_csv(args.inputs[0])
        target = out or str(Path(args.inputs[0]).with_suffix(".html"))
        Path(target).write_text(render(points, f"Rank grid: {args.keyword}" if args.keyword else "Local rank grid"), encoding="utf-8")
        print(json.dumps(stats(points), indent=2))
        print(f"wrote {target}", file=sys.stderr)
    elif args.action == "compare":
        if len(args.inputs) != 2:
            raise SystemExit("compare needs two grid CSVs: before after")
        print(json.dumps(compare(read_csv(args.inputs[0]), read_csv(args.inputs[1])), indent=2))
