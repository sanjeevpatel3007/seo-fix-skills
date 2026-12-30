#!/usr/bin/env python3
"""Find pages that no other page links to, or that are far from the home page.

Usage:
  python3 find_hidden.py <folder of HTML files | URL of the home page> [--max 200]

For a URL, pages are found through links and through the sitemap.
Needs Python 3.8 or newer. No packages to install.
"""
import argparse
import os
import re
import sys
from collections import defaultdict
from urllib.parse import urlsplit

from pages import crawl, pages, plain, table


def main():
    a = argparse.ArgumentParser(description="Find pages without links to them.")
    a.add_argument("where")
    a.add_argument("--max", type=int, default=200, help="most pages to read (default 200)")
    o = a.parse_args()

    unread = []
    if re.match(r"https?://", o.where):
        found, _, extra = crawl(o.where, o.max)
        if not found:
            sys.exit(f"Could not read {o.where}")
        everything = list(found.values())
        home = everything[0].path
        unread = [u for u in extra if u not in found]
        if not extra and len(everything) == 1:
            print("Only one page found. If the menu is made by JavaScript, give me the folder or add a sitemap.")
    elif os.path.isdir(o.where):
        everything = pages([o.where], o.max)
        home = "/"
        if not any(p.path == home for p in everything):
            sys.exit("There is no index.html in this folder. Give me the main folder of the website, or its address.")
    else:
        sys.exit(f"Not a folder or an address: {o.where}")

    known = {p.path: p for p in everything}
    links_to = defaultdict(set)
    for p in everything:
        for n in p.doc.all("a", "area"):
            if not n.get("href") or n.get("href").startswith("#"):
                continue
            try:
                url = p.full(n.get("href"))
            except ValueError:
                continue
            s = urlsplit(url)
            if s.scheme in ("", "http", "https") and (not p.url or s.netloc == urlsplit(p.url).netloc):
                target = plain(s.path)
                if target in known and target != p.path:
                    links_to[target].add(p.path)

    clicks, level = {home: 0}, [home]
    goes = defaultdict(set)
    for target, sources in links_to.items():
        for s in sources:
            goes[s].add(target)
    while level:
        level = [t for s in level for t in goes[s] if t not in clicks and not clicks.update({t: clicks[s] + 1})]

    skip = lambda p: p.noindex() or os.path.basename(p.path) == "404" or re.match(r"/google[0-9a-f]+$", p.path)
    private = [p for p in everything if skip(p) and p.path not in clicks]
    listed = [p for p in everything if not skip(p) and p.path != home]
    alone = [p for p in listed if not links_to[p.path]]
    island = [p for p in listed if links_to[p.path] and p.path not in clicks]
    far = [p for p in listed if clicks.get(p.path, 0) > 3]
    title = lambda p: p.doc.title() or "(no title)"

    if alone:
        print("\n## No page links to these\n")
        table(["Page", "Title"], [(p.where, title(p)) for p in alone])
    if island:
        print("\n## Only other hidden pages link to these\n")
        table(["Page", "Title", "Linked from"], [(p.where, title(p), ", ".join(sorted(links_to[p.path])[:5])) for p in island])
    if far:
        print("\n## More than 3 clicks from the home page\n")
        table(["Page", "Title", "Clicks"], [(p.where, title(p), clicks[p.path]) for p in far])
    if private:
        print("\nHidden with noindex, or a special page, so probably on purpose: " + ", ".join(p.where for p in private[:10]))
    if unread:
        print(f"\nIn the sitemap, but not read: {len(unread)}. They don't open, or the limit was reached. " + ", ".join(unread[:5]))
    if len(everything) >= o.max:
        print(f"\nStopped at {o.max} pages, so some of these may have links after all. Use --max to read more.")
    if everything[0].url:
        print("\nFrom outside, a page without links that is also missing in the sitemap can't be seen. If you have the files, run this on the folder too.")
    print(f"\n{len(everything)} page{'' if len(everything) == 1 else 's'} checked, {len(alone) + len(island)} to fix.")


if __name__ == "__main__":
    main()
