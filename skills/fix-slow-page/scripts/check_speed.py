#!/usr/bin/env python3
"""Find what makes a page heavy: large pictures, blocking scripts and more.

Usage:
  python3 check_speed.py <URL | folder | file.html> [more ...] [--site] [--max 20]

This looks at the files, not at real visitors. For real numbers of a live page
use https://pagespeed.web.dev
Needs Python 3.8 or newer. No packages to install.
"""
import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urlsplit

from pages import file_for, get, is_local, pages, picture_size, report

KB = 1024
BIG_PICTURE, BIG_JS, BIG_CSS, BIG_PAGE = 200 * KB, 500 * KB, 150 * KB, 3000 * KB


def weight(bytes_):
    return f"{bytes_ / KB / KB:.1f} MB" if bytes_ >= KB * KB else f"{max(1, round(bytes_ / KB))} KB"


class File:
    def __init__(self, page, address):
        self.address, self.size, self.dims, self.packed, self.found = address, 0, None, True, False
        if page.root and not address.startswith("http"):
            name = file_for(page.root, address)
            if name:
                with open(name, "rb") as f:
                    body = f.read()
                self.size, self.dims, self.found = len(body), picture_size(body), True
        elif address.startswith("http"):
            r = get(address, 15_000_000, accept="image/avif,image/webp,*/*")  # as a browser asks
            if r.status == 200:
                self.size, self.dims, self.found = r.size, picture_size(r.body), True
                self.packed = r.packed or bool(r.header("Content-Encoding"))


def number(text):
    m = re.match(r"\s*(\d+)", text or "")
    return int(m.group(1)) if m else 0


def choose(n):
    """(address, True if there are several sizes). A browser takes the size that fits, so this takes the one for a large screen."""
    sets = [n] + ([k for k in n.parent.kids if not isinstance(k, str) and k.tag == "source" and not k.get("media")] if n.parent and n.parent.tag == "picture" else [])
    for k in sets[1:] + sets[:1]:  # the first source that fits wins, and the img is the last choice
        sizes = [(float(size), kind, url.lstrip(",")) for url, size, kind in re.findall(r"(\S+)\s+([\d.]+)([wx])(?=\s*(?:,|$))", k.get("srcset"))]
        if sizes:
            want = 2 if sizes[0][1] == "x" else min(2 * number(n.get("width")) or 1600, 1600)
            fits = [s for s in sorted(sizes) if s[0] >= want]
            return (fits[0] if fits else max(sizes))[2], True
        if k is not n and k.get("srcset"):
            return k.get("srcset").split()[0], False
    return n.get("src"), False


def short(address):
    """An image service such as /_next/image?url=... shows the real name."""
    m = re.search(r"[?&]url=([^&]+)", address)
    return unquote(m.group(1)) if m else address


def words_before(doc, node):
    """How many words a visitor reads before this picture. Few words mean that it is at the top."""
    count = 0
    for n in doc.root.walk():
        if n is node:
            break
        if isinstance(n, str):
            count += len(n.split())
    return count


def look(page, cache):
    d, out = page.doc, []
    pics = [n for n in d.all("img") if n.get("src") and not n.get("src").startswith("data:")]
    scripts = [n for n in d.all("script") if n.get("src") and "nomodule" not in n.attrs]
    chosen = {id(n): choose(n) for n in pics}
    styles = [n for n in d.rel("stylesheet") if n.get("href")]
    want = {}
    for n in pics + scripts + styles:
        try:
            want[id(n)] = page.full(chosen[id(n)][0] if id(n) in chosen else n.get("src") or n.get("href"))
        except ValueError:
            want[id(n)] = ""
    new = [u for u in dict.fromkeys(want.values()) if u and u not in cache]
    with ThreadPoolExecutor(6) as pool:
        cache.update(zip(new, pool.map(lambda u: File(page, u), new)))
    at = lambda n: cache.get(want[id(n)]) or File(page, "")

    told = set()
    for i, n in enumerate(pics):
        f, name = at(n), short(n.get("src"))
        shown = 0 if chosen[id(n)][1] else number(n.get("width"))
        if name in told:
            continue
        told.add(name)
        wide = f.dims[0] if f.dims else 0
        much = f" It is {wide} pixels wide and shown at {shown}" if shown and wide > 2.2 * shown and wide > 800 else ""
        if f.size > BIG_PICTURE:
            out.append(("FIX", f"Line {n.line}: {name} is {weight(f.size)}." + (much + "." if much else "") + " Make it smaller, and save it as WebP or AVIF"))
        elif much:
            out.append(("CHECK", f"Line {n.line}: {name} is larger than needed.{much}"))
        if not (n.get("width") and n.get("height")) and "aspect-ratio" not in n.get("style"):
            out.append(("CHECK", f"Line {n.line}: {name} has no width and height, so the page can jump while it loads"))
        if i == 0 and n.get("loading").lower() == "lazy" and words_before(d, n) < 120:
            out.append(("FIX", f"Line {n.line}: the first picture ({name}) is near the top and has loading=\"lazy\", so it shows late. Remove that"))
        if i == 0 and f.size > 100 * KB and not n.get("fetchpriority") and n.get("loading").lower() != "lazy" and words_before(d, n) < 120:
            out.append(("CHECK", f"Line {n.line}: {name} is the first large picture. Add fetchpriority=\"high\""))
    late = [n for n in pics[3:] if n.get("loading").lower() != "lazy"]
    if late:
        out.append(("CHECK", f"{len(late)} pictures further down load at once. Add loading=\"lazy\" to those that are not visible at first"))

    for n in scripts:
        if n.inside("head") and "async" not in n.attrs and "defer" not in n.attrs and n.get("type").lower() != "module":
            out.append(("FIX", f"Line {n.line}: the script {n.get('src')} stops the page until it is loaded. Add defer"))
    js, css = (sum(f.size for f in {id(at(n)): at(n) for n in group}.values()) for group in (scripts, styles))
    if js > BIG_JS:
        out.append(("FIX", f"The scripts weigh {weight(js)} together. Remove what the page doesn't need"))
    if css > BIG_CSS:
        out.append(("CHECK", f"The style files weigh {weight(css)} together"))
    files = {id(at(n)): at(n) for n in pics + scripts + styles}.values()
    first = {id(at(n)): at(n) for n in pics + scripts + styles if n.get("loading").lower() != "lazy"}.values()
    total, begin = (len(page.html.encode()) + sum(f.size for f in group) for group in (files, first))
    if begin > BIG_PAGE:
        out.append(("FIX", f"The page loads {weight(begin)} at once. Under 2 MB is a good goal"))

    if page.url and not is_local(page.url):
        if page.reply.seconds > 0.8:
            out.append(("CHECK", f"The server needed {page.reply.seconds:.1f} seconds for its first answer. Under 0.8 is good. Check again, because one slow answer can be chance"))
        loose = [f.address for f in files if not f.packed and f.size > 10 * KB and re.search(r"\.(js|css|svg)$", urlsplit(f.address).path)]
        if not page.reply.packed and not page.reply.header("Content-Encoding") and len(page.html) > 10 * KB:
            loose.insert(0, "the HTML")
        if loose:
            out.append(("FIX", "Sent without compression: " + ", ".join(loose[:5]) + ". Turn on gzip or Brotli on the server"))
    lost = [f.address for f in files if f.address and not f.found]
    if lost:
        out.append(("CHECK", "Could not open: " + ", ".join(lost[:5])))
    out.append(("INFO", f"HTML, pictures, scripts and styles together: {weight(begin)}" + (f", and {weight(total - begin)} of pictures that load later" if total > begin else "")))
    return out


def main():
    a = argparse.ArgumentParser(description="Find what makes a page heavy.")
    a.add_argument("where", nargs="+")
    a.add_argument("--site", action="store_true", help="read the whole site from this address on")
    a.add_argument("--max", type=int, default=20)
    o = a.parse_args()
    cache = {}
    report([(p, look(p, cache)) for p in pages(o.where, o.max, o.site)])


if __name__ == "__main__":
    main()
