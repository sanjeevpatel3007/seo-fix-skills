#!/usr/bin/env python3
"""Find the pages that lost the most clicks from Google, and the likely reason.

Usage:
  python3 lost_clicks.py <new export> <old export> [--min-clicks 10] [--top 15]
  python3 lost_clicks.py <export that compares two periods>

An export is the zip, folder or Pages.csv from Google Search Console:
Performance > Export. Both periods should have the same number of days.
Needs Python 3.8 or newer. No packages to install. Nothing is sent anywhere.
"""
import argparse
import csv
import io
import os
import re
import sys
import zipfile


def read(path):
    with open(path, "rb") as f:
        return f.read()


def rows(data):
    return [r for r in csv.reader(io.StringIO(data.decode("utf-8-sig", "replace"))) if any(c.strip() for c in r)]


def tables(path):
    if not os.path.exists(path):
        sys.exit(f"Not found: {path}")
    if os.path.isdir(path):
        return [rows(read(os.path.join(path, n))) for n in sorted(os.listdir(path)) if n.lower().endswith(".csv")]
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            return [rows(z.read(n)) for n in z.namelist() if n.lower().endswith(".csv")]
    return [rows(read(path))]


def number(text):
    t = re.sub(r"[^\d.,]", "", text)
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", t):
        t = re.sub(r"[.,]", "", t)
    return float(t.replace(",", ".")) if t else 0.0


def position(text):
    return float(re.sub(r"[^\d.]", "", text.replace(",", ".")) or 0)


def page_table(all_tables):
    return next((t for t in all_tables if len(t) > 1 and t[1][0].startswith(("http://", "https://"))), None)


def columns(table):
    """[(clicks, views, position)] column numbers, one entry for each period, newest first."""
    head = [h.strip().lower() for h in table[0]]
    c, v, p = ([i for i, h in enumerate(head) if h.endswith(w)] for w in ("clicks", "impressions", "position"))
    if len(c) == len(v) == len(p) and c:
        found = list(zip(c, v, p))
        return found[::-1] if len(found) == 2 and "previous" in head[c[0]] else found
    if len(head) == 5:
        return [(1, 2, 4)]
    sys.exit("Could not find the columns Clicks, Impressions and Position in: " + ", ".join(table[0]))


def parse(table, cols):
    c, v, p = cols
    return {r[0].strip(): (int(number(r[c])), int(number(r[v])), position(r[p])) for r in table[1:] if len(r) > max(cols)}


def days(all_tables):
    """Number of days in the export, if it has a table with dates."""
    return next((len(t) - 1 for t in all_tables if len(t) > 1 and re.match(r"\d{4}-\d{2}-\d{2}$|\d{1,2}/\d{1,2}/\d{2,4}$", t[1][0].strip())), None)


def reason(new, old):
    (c1, v1, p1), (c0, v0, p0) = new, old
    if not v1:
        return "No views any more", "Check if the page opens, and if noindex, robots.txt or a canonical keeps it out"
    if p1 - p0 >= 1.5 or p1 > 1.35 * p0 and p1 - p0 >= 0.8:
        return f"Lower position ({p0:.1f} to {p1:.1f})", "Other pages answer better now. Update the content"
    if v0 and v1 < 0.75 * v0:
        return f"Fewer views ({v0:,} to {v1:,})", "Fewer people search for it, or it lost some searches. Check the season and the Queries tab"
    if v0 and v1 and c1 / v1 < 0.8 * c0 / v0:
        return f"Fewer people click ({100 * c0 / v0:.1f}% to {100 * c1 / v1:.1f}%)", "Improve the title and description. Google may also show the answer itself"
    return "A bit of everything", "Look at the page and its searches"


def main():
    a = argparse.ArgumentParser(description="Find pages that lost clicks.")
    a.add_argument("new")
    a.add_argument("old", nargs="?")
    a.add_argument("--min-clicks", type=int, default=10, help="skip pages that lost fewer clicks than this (default 10)")
    a.add_argument("--top", type=int, default=15)
    o = a.parse_args()

    t1 = tables(o.new)
    p1 = page_table(t1)
    if not p1:
        sys.exit("No list of pages in the new export. In Search Console open Performance, then Export > Download CSV, and give me the whole zip.")
    cols = columns(p1)
    if o.old:
        t0 = tables(o.old)
        p0 = page_table(t0)
        if not p0:
            sys.exit("No list of pages in the old export.")
        if len(cols) > 1 or len(columns(p0)) > 1:
            sys.exit("One of the exports compares two periods already. Give me that one alone.")
        new, old = parse(p1, cols[0]), parse(p0, columns(p0)[0])
        d1, d0 = days(t1), days(t0)
        if d1 and d0 and abs(d1 - d0) > 1:
            print(f"Careful: the new export has {d1} days and the old one has {d0}. Export two periods of the same length.\n")
        elif not d1 or not d0:
            print("Make sure that both exports cover the same number of days.\n")
    elif len(cols) == 2:
        new, old = parse(p1, cols[0]), parse(p1, cols[1])
        print(f"Now is \"{p1[0][cols[0][0]].strip()}\" and before is \"{p1[0][cols[1][0]].strip()}\". If this is the wrong way round, read the table the other way.\n")
    else:
        sys.exit("I need two periods. Give me two exports (new, then old), or one export made with Compare in Search Console.")

    c1, c0 = sum(x[0] for x in new.values()), sum(x[0] for x in old.values())
    print(f"All pages: {c0:,} clicks before, {c1:,} now ({100 * (c1 - c0) / max(c0, 1):+.0f}%).")

    lost = []
    for url, was in old.items():
        now = new.get(url, (0, 0, 0.0))
        gone = was[0] - now[0]
        if gone >= o.min_clicks and gone >= 0.15 * was[0]:
            lost.append((gone, url, was, now))
    lost.sort(key=lambda x: -x[0])
    big = [u for u, x in old.items() if x[0] >= o.min_clicks]
    if len(big) >= 5 and len(lost) >= 0.7 * len(big):
        print(f"\nMost pages went down ({len(lost)} of {len(big)}). Look for one cause for the whole site first: a change to the site, a block in robots.txt, a Google update or the season.")

    if not lost:
        print("\nNo page lost many clicks.")
    else:
        print("\n## Pages that lost the most clicks\n\n| Page | Clicks before | Now | Lost | What changed | What to check |\n|---|---|---|---|---|---|")
        for gone, url, was, now in lost[: o.top]:
            why, todo = reason(now, was)
            print(f"| {url.replace('|', '%7C')} | {was[0]:,} | {now[0]:,} | {gone:,} | {why} | {todo} |")
        if len(lost) > o.top:
            print(f"\nand {len(lost) - o.top} more (use --top)")
    won = sorted(((new[u][0] - old.get(u, (0,))[0], u) for u in new), reverse=True)[:3]
    won = [(n, u) for n, u in won if n >= o.min_clicks]
    if won:
        print("\n## Pages that won clicks\n")
        for n, u in won:
            print(f"- {u}: {n:,} more" + ("" if u in old else " (new page)"))
        if lost and any(u not in old for _, u in won):
            print("\nA new page may have taken over the searches of an old one. That is not a loss.")
    if len(new) >= 1000 or len(old) >= 1000:
        print("\nSearch Console exports 1,000 pages at most, so a page with few clicks can look gone when it is only missing from the list.")


if __name__ == "__main__":
    main()
