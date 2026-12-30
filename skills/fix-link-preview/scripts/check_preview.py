#!/usr/bin/env python3
"""Check the preview that WhatsApp, LinkedIn, Slack and others show for a link.

Usage:
  python3 check_preview.py <folder | file.html | URL | sitemap URL> [more ...] [--site] [--max 50]

--site reads the whole site from one address on.
Needs Python 3.8 or newer. No packages to install.
"""
import argparse
import os
from collections import Counter
from urllib.parse import urlsplit

from pages import file_for, get, is_local, pages, picture_size, plain, report


def picture(page, address):
    """(bytes, content type, problem) of the preview picture."""
    if page.root:
        name = file_for(page.root, urlsplit(address).path)
        if name:
            with open(name, "rb") as f:
                return f.read(), "", ""
        if not address.startswith("http"):
            return b"", "", "The picture file does not exist"
    if not address.startswith("http"):
        address = page.full(address)
    r = get(address)
    if not r.status and is_local(page.url or "") and not is_local(address):
        r = get(page.full(urlsplit(address).path))  # not live yet, so look for the file in the local copy
    if r.status != 200:
        return b"", "", f"The picture does not open ({r.error or r.status}): {address}"
    return r.body, r.header("Content-Type").lower(), ""


def look(page, titles, seen):
    d, out = page.doc, []
    title, text = d.meta("og:title"), d.meta("og:description")
    image = d.meta("og:image", "og:image:url", "og:image:secure_url")
    if not title:
        out.append(("CHECK", "No og:title. Most apps use the page title: \"" + d.title() + "\"") if d.title() else ("FIX", "No og:title and no page title, so the preview has no headline"))
    elif titles[title] > 1:
        out.append(("CHECK", f"og:title \"{title}\" is the same on {titles[title]} pages"))
    if not text:
        out.append(("CHECK", "No og:description. Some apps use the meta description") if d.meta("description") else ("FIX", "No og:description and no meta description"))
    if not image:
        out.append(("FIX", "No og:image, so the link shows without a picture"))
    else:
        if not image.startswith(("http://", "https://")):
            out.append(("FIX", f"og:image needs a full address that starts with https://. Now: {image}"))
        elif image.startswith("http://") and page.root:
            out.append(("CHECK", "og:image uses http://. Use https://"))
        if image not in seen:
            seen[image] = picture(page, image)
        body, kind, problem = seen[image]
        size = picture_size(body)
        if problem:
            out.append(("FIX", problem))
        elif b"<svg" in body[:600] or "svg" in kind:
            out.append(("FIX", "og:image is an SVG. Most apps can't show it. Use JPG or PNG"))
        elif not size:
            out.append(("CHECK", "Could not read the picture. Use JPG or PNG"))
        else:
            w, h = size
            kb = round(len(body) / 1024)
            if w < 300 or w / h > 4:
                out.append(("FIX", f"The picture is {w} x {h}. WhatsApp needs at least 300 pixels in width, and no more than 4 times wider than high"))
            elif w < 1200 or not 1.7 <= w / h <= 2.1:
                out.append(("CHECK", f"The picture is {w} x {h}. It works, but 1200 x 630 fills the preview without cutting"))
            if kb > 600:
                out.append(("FIX", f"The picture is {kb} KB. WhatsApp accepts 600 KB at most. Under 300 KB is safer"))
            elif kb > 300:
                out.append(("CHECK", f"The picture is {kb} KB. WhatsApp allows 600 KB, but under 300 KB is safer"))
            out.append(("OK", f"Picture {w} x {h}, {kb} KB"))
    if image and not d.meta("twitter:card"):
        out.append(("CHECK", "No twitter:card. Add summary_large_image, so that X shows a large picture"))
    link = d.meta("og:url")
    if link and plain(urlsplit(link).path) != page.path and os.path.basename(plain(urlsplit(link).path)) != os.path.basename(page.path):
        out.append(("FIX", f"og:url is another page: {link}"))
    return out


def main():
    a = argparse.ArgumentParser(description="Check link previews.")
    a.add_argument("where", nargs="+")
    a.add_argument("--site", action="store_true", help="read the whole site from this address on")
    a.add_argument("--max", type=int, default=50)
    o = a.parse_args()
    found = pages(o.where, o.max, o.site)
    titles, seen = Counter(p.doc.meta("og:title") for p in found), {}
    report([(p, look(p, titles, seen)) for p in found])


if __name__ == "__main__":
    main()
