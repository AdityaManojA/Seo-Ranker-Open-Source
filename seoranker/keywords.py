"""Group a keyword list into topic clusters and label search intent.

This works on the words alone (no search-volume or SERP data), so it organises a list
you already have; it does not tell you which keywords are worth targeting. Feed it
exports from Search Console, Keyword Planner or any keyword tool.
"""
from __future__ import annotations

import re
from collections import defaultdict

STOP = set("a an the and or of for to in on at by with from near me my your is are do does can how what why when where which who "
           "best top vs versus this that it be as".split())
INTENT = [
    ("transactional", r"\b(buy|price|prices|pricing|cost|cheap|deal|discount|coupon|order|book|booking|hire|quote|for sale|subscribe|download)\b"),
    ("local", r"\b(near me|nearby|open now|in [a-z]+$|directions|address|hours)\b"),
    ("commercial", r"\b(best|top|review|reviews|vs|versus|compare|comparison|alternative|alternatives)\b"),
    ("navigational", r"\b(login|sign in|website|official|contact|app)\b"),
    ("informational", r"\b(how|what|why|when|where|who|guide|tutorial|examples?|ideas|tips|meaning|definition)\b"),
]


def stem(word: str) -> str:
    for suffix in ("ies", "ing", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return word


def tokens(keyword: str) -> list:
    return [stem(w) for w in re.findall(r"[^\W_]+", keyword.lower()) if w not in STOP]


def intent(keyword: str) -> str:
    k = keyword.lower()
    return next((name for name, pattern in INTENT if re.search(pattern, k)), "informational")


def cluster(keywords: list, threshold: float = 0.5) -> dict:
    """Greedy clustering on token overlap: a keyword joins the first cluster whose head
    terms it shares at least `threshold` of. Deterministic for a given input order."""
    seen, clusters = set(), []
    for kw in keywords:
        k = " ".join(kw.lower().split())
        if not k or k in seen:
            continue
        seen.add(k)
        t = set(tokens(k))
        if not t:
            continue
        best, best_score = None, 0.0
        for c in clusters:
            score = len(t & c["tokens"]) / min(len(t), len(c["tokens"]))
            if score > best_score:
                best, best_score = c, score
        if best and best_score >= threshold and len(t & best["tokens"]) >= min(2, len(best["tokens"])):
            best["keywords"].append(k)
            best["counts"].update({x: best["counts"].get(x, 0) + 1 for x in t})
        else:
            clusters.append({"tokens": t, "keywords": [k], "counts": {x: 1 for x in t}})
    out = []
    for c in sorted(clusters, key=lambda c: -len(c["keywords"])):
        intents = defaultdict(int)
        for k in c["keywords"]:
            intents[intent(k)] += 1
        head = min(c["keywords"], key=len)
        order = [name for name, _ in INTENT]  # on a tie, the intent closest to a sale wins
        top = max(intents, key=lambda i: (intents[i], -order.index(i)))
        out.append({"topic": head, "size": len(c["keywords"]), "intent": top,
                    "page_type": {"transactional": "product or service page", "local": "location page or Google Business Profile",
                                  "commercial": "comparison or roundup", "navigational": "home or contact page",
                                  "informational": "guide or FAQ"}[top],
                    "keywords": c["keywords"]})
    return {"keywords": len(seen), "clusters": len(out), "rule": "one page per cluster; never two pages for the same cluster", "topics": out}
