"""Passage-level citability: how easily an answer engine can lift a passage and quote it.

The score is a transparent heuristic, not a measurement of real citations. Each
signal is one a retrieval system plausibly rewards (a passage that stands alone,
answers first, carries a checkable fact) and the weights are stated here, in one
place, so they can be argued with. See docs/METHODOLOGY.md.
"""
from __future__ import annotations

import re

from .htmlparse import WORD

SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")
DEFINITION = re.compile(r"\b(is|are|means|refers to|is defined as|consists of)\b", re.I)
PRONOUN_START = re.compile(r"^(this|that|these|those|it|they|he|she|here|there|such)\b", re.I)
NUMBER = re.compile(r"(?<![\w.])(?:[$€£₹]\s?)?\d[\d,.]*\s?(?:%|percent|km|kg|ms|s|mm|cm|m|hours?|minutes?|days?|years?|x)?(?![\w])", re.I)
SOURCE = re.compile(r"\b(according to|source:|study|survey|report(?:ed)? by|data from|research(?:ers)? (?:at|from))\b", re.I)
HEDGE = re.compile(r"\b(might|maybe|perhaps|arguably|some say|it is said|in today's world|in this article|as we all know)\b", re.I)
QUESTION = re.compile(r"\?\s*$|^(what|how|why|when|where|who|which|can|does|do|is|are|should)\b", re.I)

MIN_WORDS = 25
IDEAL = (40, 200)   # words: long enough to carry an answer, short enough to quote whole


def score_passage(heading: str, text: str) -> dict:
    words = WORD.findall(text)
    n = len(words)
    sentences = [s for s in SENT.split(text) if s.strip()]
    first = sentences[0] if sentences else ""
    signals = {
        # answers first: the opening sentence states something definite
        "answer_first": 25 if (DEFINITION.search(first) and not PRONOUN_START.match(first.strip())) else
                        (12 if not PRONOUN_START.match(first.strip()) and len(WORD.findall(first)) >= 6 else 0),
        # stands alone: does not open by pointing at text outside the passage
        "self_contained": 20 if not PRONOUN_START.match(text.strip()) else 0,
        # quotable length
        "length": 20 if IDEAL[0] <= n <= IDEAL[1] else (10 if 25 <= n <= 320 else 0),
        # carries a checkable fact
        "specifics": min(20, 7 * len(NUMBER.findall(text)) + (6 if SOURCE.search(text) else 0)),
        # sits under a heading that reads like the question it answers
        "question_heading": 10 if heading and QUESTION.search(heading.strip()) else (4 if heading else 0),
        # plain statement, no filler
        "directness": 5 if not HEDGE.search(text) else 0,
    }
    total = sum(signals.values())
    return {"heading": heading, "words": n, "score": total, "signals": signals, "preview": text[:160]}


def score_page(blocks: list) -> dict:
    """blocks: [(heading, text)]. Page score is the mean of the best five passages: an
    engine cites a passage, not a page, so the best ones are what matter."""
    scored = [score_passage(h, t) for h, t in blocks if len(WORD.findall(t)) >= MIN_WORDS]
    scored.sort(key=lambda s: -s["score"])
    top = scored[:5]
    page = round(sum(s["score"] for s in top) / len(top)) if top else 0
    return {"score": page, "passages": len(scored), "top": top, "weakest": scored[-3:] if len(scored) > 5 else []}
