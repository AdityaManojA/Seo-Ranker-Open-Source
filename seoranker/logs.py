"""Server access-log analysis: which search engines and AI crawlers actually visit,
what they fetch, and what they are served. Reads combined/common log format (nginx,
Apache, most CDNs' exports), plain or .gz."""
from __future__ import annotations

import gzip
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

LINE = re.compile(r'\S+ \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>[A-Z]+) (?P<path>\S+)[^"]*" (?P<status>\d{3}) \S+(?: "[^"]*" "(?P<ua>[^"]*)")?')
DATA = Path(__file__).parent / "data" / "ai_crawlers.json"


def bots() -> dict:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    table = {c["token"]: f"{c['owner']} ({c['purpose']})" for c in data["crawlers"]}
    table.update({b: "search engine" for b in data["search_engines"]})
    return table


def analyse(path: str) -> dict:
    table = bots()
    lower = {t.lower(): t for t in sorted(table, key=len, reverse=True)}  # longest token first
    opener = gzip.open if path.endswith(".gz") else open
    hits, status, paths, days = Counter(), defaultdict(Counter), defaultdict(Counter), defaultdict(set)
    total = parsed = 0
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            total += 1
            m = LINE.match(line)
            if not m:
                continue
            parsed += 1
            ua = (m.group("ua") or "").lower()
            bot = next((name for key, name in lower.items() if key in ua), None)
            if not bot:
                continue
            hits[bot] += 1
            status[bot][m.group("status")] += 1
            paths[bot][m.group("path").split("?")[0]] += 1
            days[bot].add(m.group("time").split(":")[0])
    report = []
    for bot, n in hits.most_common():
        errors = sum(v for k, v in status[bot].items() if k[0] in "45")
        report.append({"bot": bot, "kind": table[bot], "hits": n, "days_seen": len(days[bot]), "statuses": dict(status[bot]),
                       "error_rate": round(errors / n, 3), "top_paths": paths[bot].most_common(10)})
    return {"lines": total, "parsed": parsed, "bot_hits": sum(hits.values()), "bots": report,
            "never_seen": sorted(set(table) - set(hits)),
            "note": "User-agent strings can be faked. Confirm important bots by reverse DNS or the operator's published IP ranges."}
