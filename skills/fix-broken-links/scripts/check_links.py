#!/usr/bin/env python3
"""Find links and images that do not open.

Usage:
  python3 check_links.py <folder of HTML files | URL> [--max-pages 50] [--no-external]

A folder is read from disk. A URL is crawled, staying on the same site and
below the folder of the address you give. http://localhost works too.
Needs Python 3.8 or newer. No packages to install.
"""
import argparse
import os
import re
import socket
import ssl
import sys
import urllib.error
import urllib.request
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urldefrag, urljoin, urlsplit, urlunsplit

SKIP = {"node_modules", ".git", ".next", ".nuxt", ".svelte-kit", "vendor", "__pycache__"}
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; link-checker/1.0)", "Accept": "*/*"}


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found, self.base = [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "base" and a.get("href"):
            self.base = a["href"].strip()
        key = {"a": "href", "area": "href", "img": "src"}.get(tag)
        if key and a.get(key) is not None:
            self.found.append((a[key].strip(), "image" if tag == "img" else "link", self.getpos()[0]))


class Follow(urllib.request.HTTPRedirectHandler):
    """Remembers whether a permanent redirect was followed."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            new.moved = getattr(req, "moved", True) and code in (301, 308)
        return new


def safe(url):
    """Percent-encode spaces and other characters that a browser would fix by itself."""
    s = urlsplit(url)
    host = s.netloc
    try:
        host.encode("ascii")
    except UnicodeEncodeError:
        host = host.encode("idna").decode()
    return urlunsplit((s.scheme, host, quote(s.path, safe="/%:@!$&'()*+,;=~-._"), quote(s.query, safe="/%:@!$&'()*+,;=~-._?"), ""))


def visit(url, body=False):
    """Return (kind, note, final address, html). kind is ok, moved, broken or unsure."""
    opener = urllib.request.build_opener(Follow)
    try:
        req = urllib.request.Request(safe(url), headers=AGENT)
        with opener.open(req, timeout=15) as r:
            final = r.geturl()
            html = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace") if body and "html" in r.headers.get("Content-Type", "") else ""
            return ("ok", str(r.status), final, html)
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return ("broken", f"{e.code} not found", url, "")
        if e.code >= 500:
            return ("unsure", f"server error {e.code}", url, "")
        return ("unsure", f"answered {e.code}, many sites do this to checkers", url, "")
    except (urllib.error.URLError, OSError, ValueError, LookupError) as e:
        why = getattr(e, "reason", e)
        if isinstance(why, socket.gaierror):
            return ("broken", "this website address does not exist", url, "")
        if isinstance(why, ssl.SSLError):
            return ("unsure", "problem with its security certificate", url, "")
        if isinstance(why, ConnectionRefusedError):
            return ("broken", "nothing answers at this address", url, "")
        return ("unsure", f"no answer ({why})", url, "")


def permanent(url):
    """The new address if the first answer is a permanent redirect."""
    class Stop(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a):
            return None
    try:
        urllib.request.build_opener(Stop).open(urllib.request.Request(safe(url), headers=AGENT), timeout=15).close()
    except urllib.error.HTTPError as e:
        return e.code in (301, 308)
    except (OSError, ValueError):
        pass
    return False


def on_disk(root, page, href):
    """True if a link inside a folder of HTML files leads to a file."""
    path = unquote(urlsplit(href).path)
    if not path:
        return True
    full = os.path.join(root, path.lstrip("/")) if path.startswith("/") else os.path.join(os.path.dirname(page), path)
    full = os.path.normpath(full)
    if os.path.isdir(full):
        return any(os.path.isfile(os.path.join(full, n)) for n in ("index.html", "index.htm"))
    return os.path.isfile(full) or (not path.endswith("/") and os.path.isfile(full + ".html"))


def add(store, key, where):
    store.setdefault(key, [])
    if where not in store[key]:
        store[key].append(where)


def main():
    a = argparse.ArgumentParser(description="Find links and images that do not open.")
    a.add_argument("where")
    a.add_argument("--max-pages", type=int, default=50, help="most pages to read (default 50)")
    a.add_argument("--no-external", action="store_true", help="skip links to other websites")
    o = a.parse_args()

    broken, unsure, moved = [], [], []
    outside = OrderedDict()  # (address, kind) -> places
    pages, more, checked = 0, False, set()

    if re.match(r"https?://", o.where):
        start = urldefrag(o.where)[0]
        first = visit(start, body=True)
        if first[0] != "ok" or not first[3]:
            sys.exit(f"Could not read {start}: {first[1] if first[0] != 'ok' else 'it is not an HTML page'}")
        start = urldefrag(first[2])[0]
        home = urlsplit(start)
        below = home.path.rsplit("/", 1)[0] + "/"
        mine = lambda u: urlsplit(u).netloc == home.netloc and (urlsplit(u).path or "/").startswith(below)
        ready, queue, seen, inside = {start: first}, [start], {start}, OrderedDict()
        with ThreadPoolExecutor(6) as pool:
            while queue:
                batch, queue = queue[:12], queue[12:]
                for url, res in zip(batch, pool.map(lambda u: ready.get(u) or visit(u, body=True), batch)):
                    ready[url] = res
                    if not res[3] or not mine(res[2]):
                        continue
                    if pages >= o.max_pages:
                        more = True
                        continue
                    pages += 1
                    p = Links()
                    p.feed(res[3])
                    base = urljoin(res[2], p.base) if p.base else res[2]
                    for href, kind, line in p.found:
                        try:
                            full = urldefrag(urljoin(base, href))[0]
                            if urlsplit(full).scheme not in ("http", "https"):
                                continue
                        except ValueError:
                            broken.append((href, kind, "the address is not valid", [url]))
                            continue
                        if mine(full) and kind == "link":
                            add(inside, (full, kind), url)
                            if full not in seen:
                                seen.add(full)
                                queue.append(full)
                        elif mine(full) or not o.no_external:
                            add(outside, (full, kind), url)
                if pages >= o.max_pages and len(seen) > 20 * o.max_pages:
                    more = True
                    break
        for (url, kind), places in inside.items():
            res = ready.get(url)
            if not res:
                continue
            checked.add(url)
            if res[0] == "broken":
                broken.append((url, kind, res[1], places))
            elif res[0] == "unsure":
                unsure.append((url, kind, res[1], places))
            elif urldefrag(res[2])[0] != url and permanent(url):
                moved.append((url, kind, res[2], places))
    elif os.path.isdir(o.where):
        root = os.path.abspath(o.where)
        gone = OrderedDict()
        for folder, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP)
            for f in sorted(files):
                if not f.lower().endswith((".html", ".htm")):
                    continue
                page = os.path.join(folder, f)
                pages += 1
                p = Links()
                with open(page, encoding="utf-8", errors="replace") as file:
                    p.feed(file.read())
                for href, kind, line in p.found:
                    place = f"{os.path.relpath(page, root)}:{line}"
                    if href.startswith("//"):
                        href = "https:" + href
                    if re.match(r"https?://", href, re.I):
                        if not o.no_external:
                            add(outside, (urldefrag(href)[0], kind), place)
                    elif not re.match(r"[a-z][a-z0-9+.-]*:", href, re.I):
                        checked.add((page, href))
                        if not on_disk(root, page, href):
                            add(gone, (href, kind), place)
        if not pages:
            sys.exit("No HTML files here. If the site is built with a framework, start it and give me its address, such as http://localhost:3000")
        broken += [(href, kind, "no such file", places) for (href, kind), places in gone.items()]
    else:
        sys.exit(f"Not a folder or an address: {o.where}")

    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda k: visit(k[0]), outside))
    dns = [r for r in results if r[1] == "this website address does not exist"]
    offline = len(results) > 2 and len(dns) == len(results)
    for ((url, kind), places), res in zip(outside.items(), results):
        checked.add(url)
        if offline:
            unsure.append((url, kind, "you seem to be offline", places))
        elif res[0] == "broken":
            broken.append((url, kind, res[1], places))
        elif res[0] == "unsure":
            unsure.append((url, kind, res[1], places))
        elif urldefrag(res[2])[0].rstrip("/") != url.rstrip("/") and permanent(url):
            moved.append((url, kind, res[2], places))

    def table(title, note, items, last):
        if not items:
            return
        print(f"\n## {title}: {len(items)}\n\n{note}\n\n| Address | Type | {last} | Found on |\n|---|---|---|---|")
        for url, kind, why, places in items:
            extra = f" and {len(places) - 5} more" if len(places) > 5 else ""
            print(f"| {(url or '(empty)').replace('|', '%7C')} | {kind} | {why} | {', '.join(places[:5])}{extra} |")

    print(f"{pages} pages read, {len(checked)} links and images checked.")
    table("Broken", "These do not open. Fix or remove them.", broken, "Why")
    table("Open these by hand", "The checker could not tell. They may work fine in a browser.", unsure, "What happened")
    table("Moved for good", "These still work. Changing them to the new address saves a step.", moved, "New address")
    if not broken:
        print("\nNo broken links found.")
    if more:
        print(f"\nStopped at {o.max_pages} pages. Use --max-pages to read more.")


if __name__ == "__main__":
    main()
