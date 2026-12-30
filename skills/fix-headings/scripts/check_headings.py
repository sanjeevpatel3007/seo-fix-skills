#!/usr/bin/env python3
"""Check the headings of web pages: missing, empty, repeated or in the wrong order.

Usage:
  python3 check_headings.py <folder | file.html | URL | sitemap URL> [more ...] [--site] [--outline] [--max 50]

--site reads the whole site from one address on. --outline prints all headings.
Needs Python 3.8 or newer. No packages to install.
"""
import argparse
from collections import Counter

from pages import pages, report


def words(n):
    """Text of a heading. A picture counts through its alt text."""
    pics = " ".join(k.get("alt") for k in n.walk() if not isinstance(k, str) and k.tag == "img")
    return (n.text() + " " + pics).strip() or n.get("aria-label")


def headings(page):
    return [(int(n.tag[1]), words(n), n.line) for n in page.doc.all("h1", "h2", "h3", "h4", "h5", "h6")]


def look(page, firsts):
    out, all_ = [], headings(page)
    top = [t for level, t, _ in all_ if level == 1]
    if not top:
        out.append(("FIX", "No main heading (h1)"))
    elif len(top) > 1:
        out.append(("CHECK", f"{len(top)} main headings (h1). Google accepts this, but one is clearer: " + "; ".join(top)))
    if top and top[0] and firsts[top[0]] > 1:
        out.append(("CHECK", f"The main heading \"{top[0]}\" is the same on {firsts[top[0]]} pages"))
    before = 0
    for level, text, line in all_:
        if not text:
            out.append(("FIX", f"Line {line}: the h{level} is empty"))
        if before and level > before + 1:
            out.append(("FIX", f"Line {line}: h{level} \"{text}\" comes right after an h{before}. Use h{before + 1}"))
        before = level
    if len(all_) < 2 and len(page.doc.seen().split()) > 300:
        out.append(("CHECK", "A long text with no headings inside it. Add an h2 for each part"))
    return out


def main():
    a = argparse.ArgumentParser(description="Check headings.")
    a.add_argument("where", nargs="+")
    a.add_argument("--site", action="store_true", help="read the whole site from this address on")
    a.add_argument("--outline", action="store_true", help="print all headings")
    a.add_argument("--max", type=int, default=50)
    o = a.parse_args()
    found = pages(o.where, o.max, o.site)
    if o.outline:
        for p in found:
            print(f"\n{p.where}")
            for level, text, _ in headings(p):
                print("  " * level + f"h{level} {text or '(empty)'}")
    firsts = Counter(next((t for level, t, _ in headings(p) if level == 1), "") for p in found)
    report([(p, look(p, firsts)) for p in found])


if __name__ == "__main__":
    main()
