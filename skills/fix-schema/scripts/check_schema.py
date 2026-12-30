#!/usr/bin/env python3
"""Check the schema (JSON-LD) of web pages.

Usage:
  python3 check_schema.py <folder | file.html | URL | sitemap URL> [more ...] [--site] [--max 50]

Finds broken code, missing fields that Google asks for, and values that a
visitor can't see on the page. --site reads the whole site from one address on.
Needs Python 3.8 or newer. No packages to install.
"""
import argparse
import json
import re

from pages import pages, report

# What Google asks for. "one" means that at least one of them is needed.
NEEDS = {
    "Article": {"good": ["headline", "image", "datePublished", "author"]},
    "Product": {"must": ["name"], "one": ["offers", "review", "aggregateRating"]},
    "BreadcrumbList": {"must": ["itemListElement"]},
    "QAPage": {"must": ["mainEntity"]},
    "ProfilePage": {"must": ["mainEntity"]},
    "Recipe": {"must": ["name", "image"], "good": ["author", "recipeIngredient", "recipeInstructions", "totalTime"]},
    "Event": {"must": ["name", "startDate", "location"], "good": ["endDate", "image", "offers"]},
    "LocalBusiness": {"must": ["name", "address"], "good": ["telephone", "openingHoursSpecification", "url"]},
    "VideoObject": {"must": ["name", "thumbnailUrl", "uploadDate"], "good": ["description", "duration", "contentUrl"]},
    "JobPosting": {"must": ["title", "description", "datePosted", "hiringOrganization"], "one": ["jobLocation", "jobLocationType"]},
    "Review": {"must": ["author", "itemReviewed", "reviewRating"]},
    "SoftwareApplication": {"must": ["name", "offers"], "one": ["aggregateRating", "review"]},
    "Organization": {"good": ["name", "url", "logo"]},
    "WebSite": {"good": ["name", "url"]},
}
SAME = {"NewsArticle": "Article", "BlogPosting": "Article", "TechArticle": "Article", "MobileApplication": "SoftwareApplication",
        "WebApplication": "SoftwareApplication", "Corporation": "Organization", "OnlineStore": "Organization", "NewsMediaOrganization": "Organization",
        **{t: "LocalBusiness" for t in ("Restaurant", "Store", "Dentist", "Hotel", "CafeOrCoffeeShop", "Bakery", "MedicalBusiness", "LegalService", "ProfessionalService")}}
OLD = {"FAQPage": "Google stopped showing FAQ results in May 2026. The code does no harm, but don't add it for Google", "HowTo": "Google no longer shows how-to results. The code does no harm"}
PROOF = ("ratingValue", "reviewCount", "ratingCount", "price", "lowPrice", "highPrice")


def types(node):
    t = node.get("@type") or []
    return [re.sub(r"^.*[/#:]", "", str(x)) for x in (t if isinstance(t, list) else [t])]


def filled(v):
    return v not in (None, "", [], {})


def inner(node):
    """This item and all items inside it."""
    stack = [node]
    while stack:
        n = stack.pop()
        if isinstance(n, dict):
            yield n
            stack.extend(n.values())
        elif isinstance(n, list):
            stack.extend(n)


def on_page(value, seen):
    """True if a number is in the visible text, with a point or a comma."""
    v = str(value).strip()
    try:
        n = float(v.replace(",", ""))
    except ValueError:
        return True
    forms = {v, f"{n:.6f}".rstrip("0").rstrip("."), f"{n:.1f}", f"{n:.2f}", f"{n:,.2f}"} | ({f"{n:,.0f}"} if n == int(n) else set())
    # Many countries write 1.299,00 or 1 299,00
    forms |= {f.translate(str.maketrans(",.", ".,")) for f in forms} | {f.replace(",", " ").replace(".", ",") for f in forms}
    return any(re.search(r"(?<![\d.,])" + re.escape(f) + r"(?![\d]|[.,]\d)", seen) for f in forms)


def look_at(node, out, seen):
    kinds = types(node)
    name = " + ".join(kinds)
    for k in kinds:
        need = NEEDS.get(SAME.get(k, k), {})
        miss = [p for p in need.get("must", []) if not filled(node.get(p))]
        if need.get("one") and not any(filled(node.get(p)) for p in need["one"]):
            miss.append(" or ".join(need["one"]))
        if miss:
            out.append(("FIX", f"{name} has no {', no '.join(miss)}"))
        good = [p for p in need.get("good", []) if not filled(node.get(p))]
        if good:
            out.append(("CHECK", f"{name} could also have: {', '.join(good)}"))
        if k in OLD:
            out.append(("INFO", OLD[k]))
        if SAME.get(k, k) in ("LocalBusiness", "Organization") and (filled(node.get("aggregateRating")) or filled(node.get("review"))):
            out.append(("FIX", f"{name} has a rating of itself. Google doesn't show stars that a business gives itself on its own site. Remove it"))
    for item in inner(node):
        for p in PROOF:
            if filled(item.get(p)) and not isinstance(item[p], (dict, list)) and not on_page(item[p], seen):
                out.append(("FIX", f"{p} is {item[p]} in {name}, but visitors can't see that on the page. Show it, correct it or remove it"))
        for p, v in item.items():
            if p.startswith("date") or p.endswith("Date"):
                if isinstance(v, str) and v and not re.match(r"\d{4}-\d{2}(-\d{2}([T ]\d{2}:\d{2}.*)?)?$|\d{4}$", v):
                    out.append(("FIX", f"{p} should look like 2027-01-31. Now: {v}"))
            if p in ("image", "logo", "thumbnailUrl", "url") and isinstance(v, str) and v and not re.match(r"https?://", v):
                out.append(("FIX", f"{p} needs a full address that starts with https://. Now: {v}"))


def look(page):
    out, seen, found = [], page.doc.seen(), []
    for n in page.doc.all("script"):
        if n.get("type").lower() != "application/ld+json":
            continue
        code = "".join(k for k in n.kids if isinstance(k, str)).strip()
        try:
            data = json.loads(code)
        except ValueError as e:
            line = n.line + getattr(e, "lineno", 1) - 1
            out.append(("FIX", f"Near line {line}: the schema code is broken, so Google ignores all of it ({getattr(e, 'msg', e)}). Correct it and run this again, because it hides other problems"))
            continue
        for d in data if isinstance(data, list) else [data]:
            if not isinstance(d, dict):
                continue
            for node in d["@graph"] if isinstance(d.get("@graph"), list) else [d]:
                if not isinstance(node, dict):
                    continue
                if not types(node):
                    out.append(("FIX", "A schema item has no @type, so nobody can tell what it is"))
                    continue
                if "schema.org" not in json.dumps(node.get("@context") or d.get("@context") or ""):
                    out.append(("FIX", f"{' + '.join(types(node))} has no \"@context\": \"https://schema.org\""))
                found += types(node)
                look_at(node, out, seen)
    other = [n for n in page.doc.nodes if "itemscope" in n.attrs]
    if other:
        out.append(("INFO", f"{len(other)} items use microdata in the HTML. This script only reads JSON-LD. Test them with https://search.google.com/test/rich-results"))
    if found:
        out.append(("INFO", "Found: " + ", ".join(dict.fromkeys(found))))
    elif not out:
        out.append(("INFO", "No schema. It is optional"))
    return list(dict.fromkeys(out))


def main():
    a = argparse.ArgumentParser(description="Check schema (JSON-LD).")
    a.add_argument("where", nargs="+")
    a.add_argument("--site", action="store_true", help="read the whole site from this address on")
    a.add_argument("--max", type=int, default=50)
    o = a.parse_args()
    report([(p, look(p)) for p in pages(o.where, o.max, o.site)])


if __name__ == "__main__":
    main()
