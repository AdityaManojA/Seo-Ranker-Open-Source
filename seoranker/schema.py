"""JSON-LD validation and generation."""
from __future__ import annotations

import json
import re
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "data" / "schema_types.json").read_text(encoding="utf-8"))
TYPES, RETIRED = DATA["types"], DATA["retired"]
LOCAL_TYPES = set(DATA["local_business_types"])
PLACEHOLDERS = ("example.com", "lorem ipsum", "[your", "{{", "000-000", "123 main st", "your business name", "todo")
# Only identity fields are checked: free text (FAQ answers, descriptions) legitimately says
# things like "your business".
IDENTITY_FIELDS = ("name", "legalName", "telephone", "email", "url", "logo", "image", "address", "streetAddress", "sameAs")


def type_list(node: dict) -> list:
    t = node.get("@type", [])
    return [str(x) for x in (t if isinstance(t, list) else [t])]


def is_local(node: dict) -> bool:
    return any(t in LOCAL_TYPES for t in type_list(node))


def spec_for(node: dict) -> dict | None:
    """Most specific known spec for a node; any LocalBusiness subtype uses the LocalBusiness spec."""
    for t in type_list(node):
        if t in TYPES:
            return TYPES[t]
    if is_local(node):
        return TYPES["LocalBusiness"]
    return None


def validate(nodes: list) -> dict:
    """nodes: flattened JSON-LD nodes. Returns missing required/recommended properties,
    retired types, dangling @id references and placeholder values."""
    defined = {n["@id"] for n in nodes if "@id" in n and len(n) > 1}
    # A node holding only @id is a reference to a node defined elsewhere on the page.
    referenced = {n["@id"] for n in _refs(nodes)}
    result = {"missing_required": [], "missing_recommended": [], "retired": [], "placeholders": [],
              "dangling_ids": sorted(referenced - defined), "self_serving_rating": []}
    for n in nodes:
        types = type_list(n)
        label = "/".join(types)
        for t in types:
            if t in RETIRED:
                result["retired"].append({"type": t, "note": RETIRED[t]})
        spec = spec_for(n)
        if "Offer" in types and n.get("itemOffered") and _empty(n.get("price")):
            spec = None  # an OfferCatalog entry lists a service; only a priced offer needs price fields
        if spec:
            miss = [p for p in spec["required"] if _empty(n.get(p))]
            miss += [" or ".join(group) for group in spec.get("required_one_of", [])
                     if all(_empty(n.get(p)) for p in group)]
            if miss:
                result["missing_required"].append({"type": label, "properties": miss})
            rec = [p for p in spec["recommended"] if _empty(n.get(p))]
            if "openingHoursSpecification" in rec and not _empty(n.get("openingHours")):
                rec.remove("openingHoursSpecification")
            if rec:
                result["missing_recommended"].append({"type": label, "properties": rec})
        if (is_local(n) or "Organization" in types) and (n.get("aggregateRating") or n.get("review")):
            result["self_serving_rating"].append(label)
        blob = json.dumps({k: n[k] for k in IDENTITY_FIELDS if k in n}, ensure_ascii=False).lower()
        hits = [p for p in PLACEHOLDERS if p in blob and not (p == "todo" and "todo" not in re.findall(r"[a-z]+", blob))]
        if hits:
            result["placeholders"].append({"type": label, "found": hits})
    return result


def _refs(x, top=True):
    if isinstance(x, dict):
        if set(x) == {"@id"}:
            yield x
        for v in x.values():
            yield from _refs(v, False)
    elif isinstance(x, list):
        for v in x:
            yield from _refs(v, top)


def _empty(v) -> bool:
    return v is None or v == "" or v == [] or v == {}


# ---------------------------------------------------------------- generation

def _clean(d):
    if isinstance(d, dict):
        return {k: _clean(v) for k, v in d.items() if not _empty(_clean(v))}
    if isinstance(d, list):
        return [_clean(v) for v in d if not _empty(_clean(v))]
    return d


def organization_node(biz: dict) -> dict:
    """Build the entity node from a business profile (see examples/business.json).
    Only facts present in the profile are emitted: nothing is invented."""
    site = biz["url"].rstrip("/")
    addr = biz.get("address") or {}
    types = biz.get("schema_type") or ("LocalBusiness" if addr.get("street") else "Organization")
    node = {
        "@type": types, "@id": f"{site}/#organization", "name": biz.get("name"),
        "alternateName": biz.get("alternate_names"), "url": f"{site}/",
        "description": biz.get("description"), "logo": biz.get("logo"), "image": biz.get("images"),
        "telephone": biz.get("phone"), "email": biz.get("email"), "priceRange": biz.get("price_range"),
        "sameAs": biz.get("same_as"), "hasMap": biz.get("map_url"),
        "address": {"@type": "PostalAddress", "streetAddress": addr.get("street"),
                    "addressLocality": addr.get("city"), "addressRegion": addr.get("region"),
                    "postalCode": addr.get("postal_code"), "addressCountry": addr.get("country")} if addr else None,
        "geo": {"@type": "GeoCoordinates", "latitude": biz["geo"]["lat"], "longitude": biz["geo"]["lng"]}
        if biz.get("geo") else None,
        "openingHoursSpecification": [
            {"@type": "OpeningHoursSpecification", "dayOfWeek": h["days"], "opens": h["opens"], "closes": h["closes"]}
            for h in biz.get("hours", [])],
        "areaServed": [{"@type": "City", "name": c} for c in biz.get("areas_served", [])],
        "founder": {"@type": "Person", "name": biz["founder"]} if biz.get("founder") else None,
    }
    return _clean(node)


def website_node(biz: dict) -> dict:
    site = biz["url"].rstrip("/")
    return _clean({"@type": "WebSite", "@id": f"{site}/#website", "url": f"{site}/", "name": biz.get("name"),
                   "alternateName": biz.get("alternate_names"), "inLanguage": biz.get("language"),
                   "publisher": {"@id": f"{site}/#organization"}})


def breadcrumb_node(url: str, crumbs: list) -> dict:
    """crumbs: [(name, url), ...] from the home page down to this page."""
    return {"@type": "BreadcrumbList", "@id": f"{url}#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": name, "item": item} for i, (name, item) in enumerate(crumbs, 1)]}


def faq_node(url: str, faqs: list) -> dict:
    return {"@type": "FAQPage", "@id": f"{url}#faq", "mainEntity": [
        {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faqs]}


def graph(*nodes) -> dict:
    return {"@context": "https://schema.org", "@graph": [n for n in nodes if n]}


def script_tag(data: dict) -> str:
    body = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{body}\n</script>'
