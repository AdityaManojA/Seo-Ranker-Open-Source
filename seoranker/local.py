"""Local SEO helpers: NAP consistency across listings, a citation plan, review links."""
from __future__ import annotations

import csv
import io
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

from .fetch import fetch
from .htmlparse import parse

DATA = Path(__file__).parent / "data" / "citations.json"
ABBREV = {"street": "st", "road": "rd", "avenue": "ave", "boulevard": "blvd", "lane": "ln", "drive": "dr", "suite": "ste",
          "floor": "fl", "building": "bldg", "apartment": "apt", "number": "no", "north": "n", "south": "s", "east": "e", "west": "w",
          "and": "&", "limited": "ltd", "private": "pvt", "company": "co", "incorporated": "inc"}


def norm(text: str) -> str:
    words = re.sub(r"[^\w&]+", " ", (text or "").lower()).split()
    return " ".join(ABBREV.get(w, w) for w in words)


def phone_key(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")[-10:]


def nap_check(biz: dict, html_text: str) -> dict:
    """Does a listing page show the same name, address and phone as the profile?"""
    page = parse(html_text)
    text = norm(page.text)
    digits = re.sub(r"\D", "", page.text)
    addr = biz.get("address") or {}
    result = {"name": norm(biz.get("name", "")) in text if biz.get("name") else None,
              "phone": phone_key(biz.get("phone", "")) in digits if biz.get("phone") else None,
              "street": norm(addr.get("street", "")) in text if addr.get("street") else None,
              "city": norm(addr.get("city", "")) in text if addr.get("city") else None,
              "postal_code": str(addr.get("postal_code", "")).replace(" ", "") in page.text.replace(" ", "") if addr.get("postal_code") else None}
    checked = {k: v for k, v in result.items() if v is not None}
    result["consistent"] = all(checked.values()) if checked else None
    result["mismatches"] = [k for k, v in checked.items() if not v]
    return result


def citations(country: str = "") -> list:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    rows = list(data["global"])
    rows += data["countries"].get(country.lower(), [])
    return rows


def citation_plan(biz: dict, country: str = "") -> str:
    """A tracking sheet: one row per directory, with the exact NAP to paste."""
    a = biz.get("address") or {}
    address = ", ".join(str(x) for x in (a.get("street"), a.get("city"), a.get("region"), a.get("postal_code"), a.get("country")) if x)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["priority", "directory", "url", "type", "name", "address", "phone", "website", "status", "listing_url", "notes"])
    for c in citations(country or (a.get("country") or "")):
        w.writerow([c["priority"], c["name"], c["url"], c["type"], biz.get("name", ""), address, biz.get("phone", ""), biz.get("url", ""), "todo", "", c.get("note", "")])
    return buf.getvalue()


def review_link(place_id: str) -> str:
    return f"https://search.google.com/local/writereview?placeid={quote(place_id)}"


def whatsapp_link(phone: str, message: str) -> str:
    return f"https://wa.me/{re.sub(r'[^0-9]', '', phone)}?text={quote(message)}"


def main(args):
    if args.action == "review-link":
        if not args.place_id:
            raise SystemExit("review-link needs --place-id (find it with Google's Place ID Finder)")
        link = review_link(args.place_id)
        out = {"review_link": link}
        if args.phone:
            name = json.loads(Path(args.profile).read_text(encoding="utf-8")).get("name", "us") if args.profile else "us"
            out["whatsapp_request"] = whatsapp_link(args.phone, f"Thank you for visiting {name}. If you have a minute, we would be grateful for an honest review: {link}")
        out["policy"] = "Ask every customer, not only the happy ones. Do not offer anything in return. Both are against Google's review policy."
        print(json.dumps(out, indent=2))
        return
    if not args.profile:
        raise SystemExit(f"{args.action} needs a business profile JSON (see examples/business.json)")
    biz = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    if args.action == "citations":
        text = citation_plan(biz, args.country)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8", newline="")
            print(f"wrote {args.out}", file=sys.stderr)
        else:
            sys.stdout.write(text)
    elif args.action == "nap":
        if not args.urls:
            raise SystemExit("nap needs --urls FILE with one listing URL per line")
        rows = []
        for url in [l.strip() for l in Path(args.urls).read_text(encoding="utf-8").splitlines() if l.strip()]:
            res = fetch(url, allow_private=args.allow_private)
            if not res.ok:
                rows.append({"url": url, "consistent": None, "error": f"HTTP {res.status or res.error} (many directories block scripts: check this one by hand)"})
            else:
                rows.append({"url": url, **nap_check(biz, res.text)})
        print(json.dumps(rows, indent=2))
