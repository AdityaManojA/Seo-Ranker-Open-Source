"""robots.txt parsing per RFC 9309: grouped user-agents, case-insensitive product
tokens, longest-match precedence with Allow winning ties, `*` and `$` patterns."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).parent / "data"


@dataclass
class Robots:
    groups: list = field(default_factory=list)   # [(agents:set[str], rules:list[(allow:bool, pattern:str)])]
    sitemaps: list = field(default_factory=list)
    content_signals: list = field(default_factory=list)
    crawl_delays: dict = field(default_factory=dict)
    unknown: list = field(default_factory=list)

    def _rules(self, agent: str) -> list | None:
        agent = agent.lower()
        merged, found = [], False
        for agents, rules in self.groups:
            if agent in agents:
                merged += rules
                found = True
        if found:
            return merged
        star = [r for agents, rules in self.groups if "*" in agents for r in rules]
        return star if any("*" in a for a, _ in self.groups) else None

    def has_group(self, agent: str) -> bool:
        return any(agent.lower() in agents for agents, _ in self.groups)

    def allowed(self, agent: str, path: str = "/") -> bool:
        rules = self._rules(agent)
        if not rules:
            return True
        best_len, best_allow = -1, True
        for allow, pattern in rules:
            if not pattern:
                continue
            if _match(pattern, path):
                length = len(pattern)
                if length > best_len or (length == best_len and allow):
                    best_len, best_allow = length, allow
        return best_allow

    def crawl_delay(self, agent: str) -> float:
        """Seconds asked for by the group that applies to agent; 0 when none."""
        agent = agent.lower()
        value = self.crawl_delays.get(agent if self.has_group(agent) else "*", "")
        try:
            # shortcut: capped at 120 s so a typo like 86400 cannot hang an audit; raise if a real site needs more
            return min(120.0, max(0.0, float(value)))
        except ValueError:
            return 0.0

    def blocks_everything(self, agent: str = "*") -> bool:
        return not self.allowed(agent, "/")


def _match(pattern: str, path: str) -> bool:
    regex = "".join(".*" if c == "*" else re.escape(c) for c in pattern.rstrip("$"))
    if pattern.endswith("$"):
        regex += "$"
    return re.match(regex, path) is not None


def parse(text: str) -> Robots:
    r = Robots()
    agents: set = set()
    rules: list = []
    last_was_agent = False
    for raw in text.lstrip("﻿").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if not last_was_agent:
                if agents:
                    r.groups.append((agents, rules))
                agents, rules = set(), []
            agents.add(value.lower())
            last_was_agent = True
            continue
        if key in ("allow", "disallow"):
            if agents:
                rules.append((key == "allow", value))
        elif key == "sitemap":
            r.sitemaps.append(value)
        elif key == "content-signal":
            r.content_signals.append(value)
        elif key == "crawl-delay":
            for a in agents:
                r.crawl_delays[a] = value
        else:
            r.unknown.append(key)
        last_was_agent = False
    if agents:
        r.groups.append((agents, rules))
    return r


def ai_crawlers() -> list:
    return json.loads((DATA / "ai_crawlers.json").read_text(encoding="utf-8"))["crawlers"]


def ai_matrix(robots: Robots, path: str = "/") -> list:
    """Per AI crawler: whether it may fetch `path`, and whether it is named explicitly."""
    return [{**c, "allowed": robots.allowed(c["token"], path), "explicit": robots.has_group(c["token"])}
            for c in ai_crawlers()]


def generate(sitemap_url: str = "", disallow: list | None = None, ai: str = "allow",
             block_training: bool = False) -> str:
    """Build a robots.txt. ai: allow | block. block_training keeps search/answer bots but
    blocks the training-only crawlers."""
    disallow = disallow or []
    lines = ["User-agent: *", "Allow: /"] + [f"Disallow: {d}" for d in disallow] + [""]
    for c in ai_crawlers():
        blocked = ai == "block" or (block_training and c["purpose"] == "training")
        lines.append(f"# {c['owner']}: {c['purpose']}")
        lines.append(f"User-agent: {c['token']}")
        lines += ["Disallow: /"] if blocked else ["Allow: /"] + [f"Disallow: {d}" for d in disallow]
        lines.append("")
    if sitemap_url:
        lines.append(f"Sitemap: {sitemap_url}")
    return "\n".join(lines).rstrip() + "\n"
