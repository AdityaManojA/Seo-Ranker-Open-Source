"""llms.txt (https://llmstxt.org) validation and generation."""
from __future__ import annotations

import re

LINK = re.compile(r"^\s*[-*]\s*\[([^\]]+)\]\(([^)\s]+)\)\s*(?::\s*(.*))?$")
BARE_LINK = re.compile(r"^\s*\[([^\]]+)\]\(([^)\s]+)\)")


def validate(text: str) -> dict:
    """Check the llmstxt.org shape: an H1 first, an optional blockquote summary, then H2
    sections holding markdown link lists."""
    lines = [l.rstrip() for l in text.lstrip("﻿").splitlines()]
    content = [l for l in lines if l.strip()]
    issues, links, sections = [], [], 0
    if not content:
        return {"valid": False, "issues": ["file is empty"], "links": 0, "sections": 0}
    if not content[0].startswith("# "):
        issues.append("first line must be an H1 with the site or project name (found: %r)" % content[0][:60])
    if not any(l.startswith("> ") for l in content[:6]):
        issues.append("no blockquote summary (a line starting with '> ') near the top")
    bare = 0
    for l in content:
        if l.startswith("## "):
            sections += 1
        m = LINK.match(l)
        if m:
            links.append({"title": m.group(1), "url": m.group(2), "desc": (m.group(3) or "").strip()})
        elif BARE_LINK.match(l):
            bare += 1
    if not sections:
        issues.append("no H2 sections")
    if bare:
        issues.append(f"{bare} link(s) are not list items: write them as '- [Title](url): description'")
    if not links and not bare:
        issues.append("no links")
    relative = [l["url"] for l in links if not l["url"].startswith(("http://", "https://"))]
    if relative:
        issues.append(f"{len(relative)} relative URL(s); use absolute URLs")
    undescribed = sum(1 for l in links if not l["desc"])
    if links and undescribed > len(links) / 2:
        issues.append(f"{undescribed} of {len(links)} links have no description")
    return {"valid": not issues, "issues": issues, "links": len(links) + bare, "sections": sections,
            "urls": [l["url"] for l in links]}


def generate(name: str, summary: str, sections: dict, facts: list | None = None) -> str:
    """sections: {"Section title": [{"title", "url", "desc"}]}. facts: plain strings that
    must match the page copy and the schema exactly. Nothing is invented here: entries
    without a description are written without one."""
    out = [f"# {name}", ""]
    if summary:
        out += [f"> {' '.join(summary.split())}", ""]
    if facts:
        out += ["## Key facts", ""] + [f"- {f}" for f in facts] + [""]
    for title, items in sections.items():
        if not items:
            continue
        out += [f"## {title}", ""]
        for it in items:
            line = f"- [{it['title']}]({it['url']})"
            out.append(f"{line}: {it['desc']}" if it.get("desc") else line)
        out.append("")
    return "\n".join(out).rstrip() + "\n"
