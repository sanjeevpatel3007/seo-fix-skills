#!/usr/bin/env python3
"""Check the title and meta description of web pages.

Usage:
  python3 check_titles.py <folder | file.html | URL | sitemap URL> [more ...] [--max 100]

Needs Python 3.8 or newer. No packages to install.
"""
import argparse
import gzip
import os
import re
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

SKIP = {"node_modules", ".git", ".next", ".nuxt", ".svelte-kit", "vendor", "__pycache__"}
# low, good, most, high. Good is good..most. Google cuts by width, not by a fixed count, so these are guides.
LIMITS = {"title": (20, 41, 60, 75), "description": (50, 101, 160, 200)}


def judge(kind, text):
    n = len(text)
    low, good, most, high = LIMITS[kind]
    if not n:
        return "Missing"
    if n < low:
        return "Too short"
    if n < good:
        return "Short"
    if n <= most:
        return "Good"
    return "Long" if n <= high else "Too long"


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titles, self.descriptions, self.noindex, self.canonical = [], [], False, ""
        self.svg = 0
        self.on = False

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "svg":
            self.svg += 1
        elif tag == "title" and not self.svg:
            self.on = True
            self.titles.append("")
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.canonical = self.canonical or a.get("href", "").strip()
        elif tag == "meta":
            name = a.get("name", "").strip().lower()
            if name == "description":
                self.descriptions.append(tidy(a.get("content", "")))
            elif name in ("robots", "googlebot") and re.search(r"\b(noindex|none)\b", a.get("content", "").lower()):
                self.noindex = True

    def handle_endtag(self, tag):
        if tag == "svg":
            self.svg = max(0, self.svg - 1)
        elif tag == "title":
            self.on = False

    def handle_data(self, data):
        if self.on:
            self.titles[-1] += data


def short(path):
    """/a/index.html, /a/ and /a.html all become comparable."""
    return re.sub(r"(^|/)index$", "", re.sub(r"\.html?$", "", unquote(path).strip("/"))).strip("/").lower()


def elsewhere(where, canonical):
    """True if the canonical address is clearly another page."""
    if not canonical:
        return False
    if where.startswith("http"):
        return short(urlsplit(urljoin(where, canonical)).path) != short(urlsplit(where).path)
    file, target = short(os.path.abspath(where)).split("/"), short(urlsplit(canonical).path).split("/")
    if target == [""]:
        return not re.match(r"index\.html?$", os.path.basename(where), re.I)
    return file[-1] != target[-1]


def tidy(text):
    return re.sub(r"\s+", " ", text).strip()


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; page-checker/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read(5_000_000)
        if data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
        charset = r.headers.get_content_charset() or "utf-8"
    try:
        return data.decode(charset, "replace")
    except LookupError:
        return data.decode("utf-8", "replace")


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def sitemap(url, limit, depth=0):
    text = fetch(url)
    found = [re.sub(r"&amp;", "&", u.strip()) for u in re.findall(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", text, re.S)]
    if "<sitemapindex" not in text:
        return found
    out = []
    for u in found if depth == 0 else []:
        out += sitemap(u, limit, 1)
        if len(out) >= limit:
            break
    return out


def targets(items, limit):
    for item in items:
        if re.match(r"https?://", item):
            if re.search(r"\.xml(\.gz)?($|\?)", item):
                try:
                    yield from sitemap(item, limit)
                except (OSError, ValueError) as e:
                    print(f"Could not open the sitemap {item}: {e}", file=sys.stderr)
            else:
                yield item
        elif os.path.isdir(item):
            for root, dirs, files in os.walk(item):
                dirs[:] = sorted(d for d in dirs if d not in SKIP)
                for f in sorted(files):
                    if f.lower().endswith((".html", ".htm")):
                        yield os.path.join(root, f)
        elif os.path.isfile(item):
            yield item
        else:
            print(f"Not found: {item}", file=sys.stderr)


def cell(text, most=110):
    text = text.replace("|", "\\|")
    return text if len(text) <= most else text[:most] + "…"


def main():
    a = argparse.ArgumentParser(description="Check titles and meta descriptions.")
    a.add_argument("where", nargs="+")
    a.add_argument("--max", type=int, default=100, help="most pages to check (default 100)")
    o = a.parse_args()

    done, failed, hidden, away, more = [], [], [], [], False
    for i, t in enumerate(dict.fromkeys(targets(o.where, o.max))):
        if i >= o.max:
            more = True
            break
        try:
            html = fetch(t) if t.startswith("http") else read(t)
        except (OSError, ValueError) as e:
            failed.append((t, e))
            continue
        p = Page()
        p.feed(html)
        if elsewhere(t, p.canonical):
            away.append((t, p.canonical))
        (hidden if p.noindex else done).append((t, [tidy(x) for x in p.titles], p.descriptions))
    if not done and not hidden and not failed:
        sys.exit("No HTML pages found. If the site is built with a framework, start it and give me its address, such as http://localhost:3000")

    same = {"title": defaultdict(list), "description": defaultdict(list)}
    for t, titles, descs in done:
        for kind, values in (("title", titles), ("description", descs)):
            if values and values[0]:
                same[kind][values[0].lower()].append(t)

    print("| Page | Title | Length | Result | Description | Length | Result |\n|---|---|---|---|---|---|---|")
    bad = 0
    for t, titles, descs in done:
        row, ok = [], True
        for kind, values in (("title", titles), ("description", descs)):
            text = values[0] if values else ""
            notes = [judge(kind, text)]
            if text and len(same[kind][text.lower()]) > 1:
                notes.append("Same as another page")
            if len(values) > 1:
                notes.append(f"{len(values)} on this page")
            ok = ok and notes == ["Good"]
            row += [cell(text) or "-", f"{len(text)}/{LIMITS[kind][2]}", ", ".join(notes)]
        bad += not ok
        print(f"| {cell(t, 200)} | " + " | ".join(row) + " |")
    print(f"\n{len(done)} pages checked, {bad} to fix.")
    if hidden:
        print(f"Skipped {len(hidden)} with noindex, because Google does not show them: " + ", ".join(h[0] for h in hidden[:10]))
    for t, c in away:
        print(f"Canonical of {t} is another page: {c}. Google may show that page instead, so fix this first.")
    for t, e in failed:
        print(f"Could not open {t}: {e}")
    if more:
        print(f"Stopped at {o.max} pages. Use --max to check more.")


if __name__ == "__main__":
    main()
