"""Optional JavaScript rendering through a locally installed Chrome, Edge or Chromium.

No browser is bundled and nothing is installed. If none is found, callers get a clear
"not measured" instead of a guess. Rendering compares what a crawler that does not run
JavaScript receives with what a visitor sees.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .fetch import fetch, _is_public_host
from .htmlparse import WORD, parse
from urllib.parse import urlsplit

CANDIDATES = [
    os.environ.get("SEO_RANKER_BROWSER", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]
NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge"]


def find_browser() -> str:
    for c in CANDIDATES:
        if c and Path(c).is_file():
            return c
    for n in NAMES:
        found = shutil.which(n)
        if found:
            return found
    return ""


def rendered_html(url: str, timeout: int = 45, budget_ms: int = 8000, allow_private: bool = False) -> tuple[str, str]:
    """(html, error). Runs the browser headless with a throwaway profile."""
    host = urlsplit(url).hostname or ""
    if not allow_private and not _is_public_host(host):
        return "", f"refused private or loopback host {host} (pass --allow-private)"
    browser = find_browser()
    if not browser:
        return "", "no Chrome, Edge or Chromium found (set SEO_RANKER_BROWSER to its path)"
    with tempfile.TemporaryDirectory(prefix="seo-ranker-") as profile:
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
               "--disable-extensions", "--mute-audio", f"--user-data-dir={profile}",
               f"--virtual-time-budget={budget_ms}", "--dump-dom", url]
        try:
            done = subprocess.run(cmd, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "", f"browser did not finish within {timeout}s"
        except OSError as exc:
            return "", f"could not start the browser: {exc}"
    html = done.stdout.decode("utf-8", errors="replace")
    # Chrome on Windows can write UTF-8 that was already decoded once as cp1252 ("â€“" for "–").
    if "â€" in html or "Ã" in html:
        try:
            html = html.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    if not html.strip():
        return "", "browser returned no HTML: " + done.stderr.decode("utf-8", errors="replace")[-200:]
    return html, ""


def summary(page) -> dict:
    return {"title": page.title, "words": page.words, "all_words": len(WORD.findall(page.text)), "h1": [h for lvl, h in page.headings if lvl == 1][:3],
            "canonical": page.canonical, "links": len({a["abs"] for a in page.anchors if a["internal"]}),
            "schema_types": sorted(page.types()), "description": page.meta("description")}


def parity(raw: dict, rendered: dict) -> tuple[str, str]:
    """pass/warn/fail for how much of the rendered page a non-rendering crawler gets."""
    if rendered["words"] < 50:
        return "na", "rendered page has too little text to compare"
    share = raw["words"] / rendered["words"]
    differs = [k for k in ("title", "canonical", "description") if raw[k] != rendered[k]]
    if raw["schema_types"] != rendered["schema_types"] and set(rendered["schema_types"]) - set(raw["schema_types"]):
        differs.append("structured data")
    status = "pass" if share >= 0.7 and not differs else "warn" if share >= 0.3 else "fail"
    note = f"crawler without JavaScript sees {raw['words']} of {rendered['words']} words ({min(share, 1):.0%})"
    if differs:
        note += "; differs after rendering: " + ", ".join(differs)
    # The reverse problem: pre-rendered HTML carrying far more text than visitors are shown.
    if raw["all_words"] > 2 * max(rendered["all_words"], 1) and raw["all_words"] - rendered["all_words"] > 300:
        status = "warn" if status == "pass" else status
        note += (f"; the HTML has {raw['all_words']} words but the rendered page shows {rendered['all_words']}: "
                 "text crawlers get and visitors do not see can be treated as cloaking")
    return status, note


def compare(url: str, allow_private: bool = False) -> dict:
    res = fetch(url, allow_private=allow_private)
    if res.error:
        return {"url": url, "error": res.error}
    raw = summary(parse(res.text, res.final_url))
    html, err = rendered_html(res.final_url, allow_private=allow_private)
    if err:
        return {"url": res.final_url, "raw": raw, "rendered": None, "status": "na", "note": err}
    rendered = summary(parse(html, res.final_url))
    status, note = parity(raw, rendered)
    return {"url": res.final_url, "raw": raw, "rendered": rendered, "status": status, "note": note}
