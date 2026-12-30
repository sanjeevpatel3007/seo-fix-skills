#!/usr/bin/env python3
"""Find pages that Google shows a lot but few people click.

Usage:
  python3 low_clicks.py <export.zip | export folder | Pages.csv> [--min-views 100] [--top 15]

The input is the export from Google Search Console: Performance > Export.
Each page is compared with the other pages of the same site that sit at a
similar position, so no made-up "normal CTR" numbers are used.
Needs Python 3.8 or newer. No packages to install. Nothing is sent anywhere.
"""
import argparse
import csv
import io
import os
import re
import sys
import zipfile
from statistics import median
from urllib.parse import unquote, urlparse

BANDS = [(0, 3.5, "1-3"), (3.5, 6.5, "4-6"), (6.5, 10.5, "7-10"), (10.5, 20.5, "11-20")]
ENOUGH = 5  # pages needed in a band before a comparison means anything


def read_tables(path):
    """Return {file name: rows} for a zip, a folder or one CSV file."""
    if os.path.isdir(path):
        names = [n for n in sorted(os.listdir(path)) if n.lower().endswith(".csv")]
        return {n: rows(read(os.path.join(path, n))) for n in names}
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            return {os.path.basename(n): rows(z.read(n)) for n in z.namelist() if n.lower().endswith(".csv")}
    return {os.path.basename(path): rows(read(path))}


def read(path):
    with open(path, "rb") as f:
        return f.read()


def rows(data):
    text = data.decode("utf-8-sig", "replace")
    return [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]


def number(text):
    """1,234 and 9.1 and 9,1 all occur, depending on the language of the account."""
    t = re.sub(r"[^\d.,]", "", text)
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", t):
        t = re.sub(r"[.,]", "", t)
    return float(t.replace(",", ".")) if t else 0.0


def parse(table):
    """Rows of (name, clicks, views, position). Columns are found by name, then by order."""
    head = [h.strip().lower() for h in table[0]]
    if sum("clicks" in h for h in head) > 1:
        sys.exit("This export compares two periods. In Search Console choose one period, then export again.")
    try:
        c, v, p = head.index("clicks"), head.index("impressions"), head.index("position")
    except ValueError:
        if len(head) != 5:
            sys.exit("Could not find the columns Clicks, Impressions and Position in: " + ", ".join(table[0]))
        c, v, p = 1, 2, 4  # Search Console order: name, clicks, impressions, CTR, position
    out = []
    for r in table[1:]:
        if len(r) > max(c, v, p):
            out.append((r[0].strip(), int(number(r[c])), int(number(r[v])), float(re.sub(r"[^\d.]", "", r[p].replace(",", ".")) or 0)))
    return out


def is_pages(table):
    return len(table) > 1 and table[1][0].startswith(("http://", "https://"))


def words(text):
    return {w for w in re.findall(r"\w{3,}", unquote(text).lower()) if w not in {"the", "and", "for", "with", "how", "what", "html", "www", "com"}}


def cell(text):
    return re.sub(r"\s+", " ", text).replace("|", "\\|")


def main():
    a = argparse.ArgumentParser(description="Find pages with many Google views and few clicks.")
    a.add_argument("path")
    a.add_argument("--min-views", type=int, default=100, help="skip pages shown fewer times than this (default 100)")
    a.add_argument("--top", type=int, default=15)
    o = a.parse_args()
    if not os.path.exists(o.path):
        sys.exit(f"Not found: {o.path}")

    tables = read_tables(o.path)
    pages = next((parse(t) for t in tables.values() if is_pages(t)), None)
    if not pages:
        sys.exit("No list of pages in this export. In Search Console open Performance, then Export > Download CSV, and give me the whole zip.")
    queries = next((parse(t) for n, t in tables.items() if len(t) > 1 and not is_pages(t) and ("quer" in n.lower() or "quer" in t[0][0].lower())), [])

    clicks, views = sum(p[1] for p in pages), sum(p[2] for p in pages)
    print(f"{len(pages)} pages, {views:,} views, {clicks:,} clicks, {100 * clicks / max(views, 1):.1f}% clicked\n")

    usable = [p for p in pages if p[2] >= o.min_views]
    found, by_eye = [], []
    for low, high, name in BANDS:
        band = [p for p in usable if low <= p[3] < high]
        if len(band) < ENOUGH:
            by_eye += [(p, name) for p in band]
            continue
        usual = median(p[1] / p[2] for p in band)
        for p in band:
            missed = round(p[2] * (usual - p[1] / p[2]))
            if missed >= 1 and p[1] / p[2] < 0.75 * usual:
                found.append((missed, p, name, usual))
    found.sort(key=lambda x: -x[0])

    if found:
        print("## Fix these first\n")
        print("\"Usual\" is the middle CTR of your own pages at a similar position. \"Missed\" is an estimate, not a promise.\n")
        print("| Page | Views | Clicks | CTR | Position | Usual | Missed clicks |\n|---|---|---|---|---|---|---|")
        for missed, (url, c, v, pos), name, usual in found[: o.top]:
            print(f"| {cell(url)} | {v:,} | {c:,} | {100 * c / v:.1f}% | {pos:.1f} | {100 * usual:.1f}% at {name} | about {missed:,} |")
        if len(found) > o.top:
            print(f"\nand {len(found) - o.top} more (use --top)")
    else:
        print("No page is clearly below the usual CTR of your own pages.")

    if by_eye:
        by_eye.sort(key=lambda x: -x[0][2])
        print(f"\n## Too few pages to compare\n\nFewer than {ENOUGH} pages sit at these positions, so judge them by eye.\n")
        print("| Page | Views | Clicks | CTR | Position |\n|---|---|---|---|---|")
        for (url, c, v, pos), _ in by_eye[: o.top]:
            print(f"| {cell(url)} | {v:,} | {c:,} | {100 * c / v:.1f}% | {pos:.1f} |")

    if found and queries:
        print("\n## Searches that may belong to these pages\n\nA guess from the words in the address. The export does not say which search led to which page.\n")
        used = set()
        for _, (url, *_rest), _, _ in found[: o.top]:
            slug = words(urlparse(url).path)
            match = sorted((q for q in queries if len(slug & words(q[0])) >= min(2, len(slug)) and slug), key=lambda q: -q[2])[:4]
            used.update(q[0] for q in match)
            text = "; ".join(f"{cell(q[0])} ({q[2]:,} views, {100 * q[1] / max(q[2], 1):.1f}%)" for q in match)
            print(f"- {cell(url)}: {text or 'no match'}")
        rest = sorted((q for q in queries if q[0] not in used and q[3] < 20.5 and q[2] >= o.min_views), key=lambda q: -q[2])[:10]
        if rest:
            print("\nOther big searches. Read the pages to see where they belong:\n")
            for q in rest:
                print(f"- {cell(q[0])}: {q[2]:,} views, {100 * q[1] / max(q[2], 1):.1f}% clicked, position {q[3]:.1f}")

    far = [p for p in usable if p[3] >= 20.5]
    small = len(pages) - len(usable)
    notes = []
    if far:
        notes.append(f"Below position 20: {len(far)}. People rarely see these pages, so a new title will not help much. They need better content first.")
    if small:
        notes.append(f"Skipped, with fewer than {o.min_views} views: {small}.")
    if len(pages) >= 1000:
        notes.append("Search Console exports 1,000 pages at most, so smaller pages may be missing.")
    if notes:
        print("\n## Notes\n\n" + "\n".join("- " + n for n in notes))


if __name__ == "__main__":
    main()
