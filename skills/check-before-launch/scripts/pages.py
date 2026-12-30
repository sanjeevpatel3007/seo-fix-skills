"""Opens web pages from a folder, an address or a sitemap, and reads their HTML.

Several skills use this file. Each one has its own copy, so that a skill still
works when you copy only its folder. Change all copies together: a test checks it.
Needs Python 3.8 or newer. No packages to install.
"""
import http.client
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
import zlib
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urldefrag, urljoin, urlsplit, urlunsplit

SKIP = {"node_modules", ".git", ".next", ".nuxt", ".svelte-kit", "vendor", "__pycache__"}
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; page-checker/1.0)"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
UNSEEN = {"script", "style", "noscript", "template", "title", "svg"}


# ---- the web ----

class Reply:
    """One answer from a server. status 0 means no answer, and error says why."""
    def __init__(self, url, status=0, headers=None, body=b"", seconds=0.0, error="", packed=False, size=0):
        self.url, self.status, self.headers, self.body = url, status, headers, body
        self.seconds, self.error, self.packed, self.size = seconds, error, packed, size

    def header(self, name):
        return (self.headers.get(name) or "") if self.headers else ""

    @property
    def text(self):
        charset = (self.headers.get_content_charset() if self.headers else None) or "utf-8"
        try:
            return self.body.decode(charset, "replace")
        except LookupError:
            return self.body.decode("utf-8", "replace")


class NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def safe(url):
    """Encode spaces and other characters that a browser fixes by itself."""
    s = urlsplit(url)
    host = s.netloc
    try:
        host.encode("ascii")
    except UnicodeEncodeError:
        host = host.encode("idna").decode()
    return urlunsplit((s.scheme, host, quote(s.path, safe="/%:@!$&'()*+,;=~-._"), quote(s.query, safe="/%:@!$&'()*+,;=~-._?"), ""))


def get(url, limit=8_000_000, follow=True, accept="*/*"):
    began = time.time()
    try:
        opener = urllib.request.build_opener(*([] if follow else [NoFollow]))
        r = opener.open(urllib.request.Request(safe(url), headers={**AGENT, "Accept": accept, "Accept-Encoding": "gzip"}), timeout=20)
    except urllib.error.HTTPError as e:
        r = e
    except (OSError, ValueError) as e:
        why = getattr(e, "reason", e)
        return Reply(url, error="no website at this address" if isinstance(why, socket.gaierror) else str(why))
    seconds = time.time() - began
    try:
        with r:
            body = r.read(limit)
            size, packed = len(body), body[:2] == b"\x1f\x8b"
            if packed:
                body = zlib.decompressobj(31).decompress(body)  # also works if the end is cut off
            return Reply(r.geturl() or url, r.getcode(), r.headers, body, seconds, "", packed, size)
    except (OSError, zlib.error, http.client.HTTPException, ValueError) as e:
        return Reply(url, error=str(e))


def is_local(url):
    host = urlsplit(url).hostname or ""
    return host in ("localhost", "127.0.0.1", "::1") or host.endswith((".local", ".localhost", ".test"))


# ---- HTML ----

class Node:
    def __init__(self, tag, attrs=None, line=0, parent=None):
        self.tag, self.attrs, self.line, self.parent, self.kids = tag, attrs or {}, line, parent, []

    def get(self, name, default=""):
        return (self.attrs.get(name, default) or "").strip()

    def walk(self):
        stack = [self]
        while stack:
            n = stack.pop()
            yield n
            if isinstance(n, Node):
                stack.extend(reversed(n.kids))

    def text(self, skip=()):
        """All text inside, in order. skip leaves out the content of some tags."""
        out, stack = [], [self]
        while stack:
            n = stack.pop()
            if isinstance(n, str):
                out.append(n)
            elif n is self or n.tag not in skip:
                stack.extend(reversed(n.kids))
        return tidy(" ".join(out))

    def inside(self, *tags):
        n = self.parent
        while n:
            if n.tag in tags:
                return True
            n = n.parent
        return False


class Doc(HTMLParser):
    """A small, forgiving HTML tree."""
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = self.at = Node("root")
        self.nodes = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        n = Node(tag, {k: v or "" for k, v in reversed(attrs)}, self.getpos()[0], self.at)
        self.at.kids.append(n)
        self.nodes.append(n)
        if tag not in VOID:
            self.at = n

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.at = self.at.parent

    def handle_endtag(self, tag):
        n = self.at
        while n.parent and n.tag != tag:
            n = n.parent
        if n.parent:
            self.at = n.parent

    def handle_data(self, data):
        self.at.kids.append(data)

    def all(self, *tags):
        return [n for n in self.nodes if n.tag in tags]

    def title(self):
        return next((n.text() for n in self.all("title") if not n.inside("svg")), "")

    def meta(self, *names):
        """The content of the first <meta> with one of these names (name or property)."""
        for want in names:
            for n in self.all("meta"):
                if want in (n.get("name").lower(), n.get("property").lower()) and n.get("content"):
                    return tidy(n.get("content"))
        return ""

    def rel(self, word):
        return [n for n in self.all("link") if word in n.get("rel").lower().split()]

    def seen(self):
        """The text that a visitor can read, without scripts."""
        return self.root.text(UNSEEN)


def tidy(text):
    return re.sub(r"\s+", " ", text).strip()


# ---- pages ----

class Page:
    """where is the file or address to show. root is the folder, for files."""
    def __init__(self, where, html, root=None, reply=None):
        self.where, self.html, self.root, self.reply = where, html, root, reply
        self.url = reply.url if reply else None
        self.doc = Doc(html)

    @property
    def path(self):
        """The path on the website, such as /blog/post. index.html and .html are left out."""
        raw = urlsplit(self.url).path if self.url else "/" + os.path.relpath(self.where, self.root).replace(os.sep, "/")
        return plain(raw)

    def full(self, href):
        """The full address of a link. Links in files get a path that starts with /."""
        base = next((n.get("href") for n in self.doc.all("base") if n.get("href")), "")
        here = self.url or "/" + os.path.relpath(self.where, self.root).replace(os.sep, "/")
        return urldefrag(urljoin(urljoin(here, base), href.strip()))[0]

    def noindex(self):
        rules = " ".join(n.get("content").lower() for n in self.doc.all("meta") if n.get("name").lower() in ("robots", "googlebot"))
        if self.reply:
            rules += " " + " ".join(v for v in self.reply.headers.get_all("X-Robots-Tag") or [] if not re.match(r"\s*(?!googlebot)[a-z0-9_-]+\s*:\s*(noindex|none)", v, re.I)).lower()
        return bool(re.search(r"\b(noindex|none)\b", rules))


def plain(path):
    """/a/index.html, /a/ and /a.html become the same path: /a"""
    path = re.sub(r"\.html?$", "", unquote(path), flags=re.I)
    return re.sub(r"(^|/)index$", r"\1", path).rstrip("/") or "/"


def file_for(root, path):
    """The file inside a folder that a path such as /blog/ or /a.png leads to, or None."""
    full = os.path.normpath(os.path.join(root, unquote(urlsplit(path).path).lstrip("/")))
    if os.path.relpath(full, root).startswith(".."):
        return None
    for name in (full, os.path.join(full, "index.html"), os.path.join(full, "index.htm"), full + ".html"):
        if os.path.isfile(name):
            return name
    return None


def sitemap(url, limit=500):
    """All addresses in a sitemap. A sitemap can list other sitemaps."""
    out, queue, budget = [], [url], 20
    while queue and budget and len(out) < limit:
        budget -= 1
        r = get(queue.pop(0))
        if r.status != 200:
            continue
        found = [u.strip().replace("&amp;", "&") for u in re.findall(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", r.text, re.S)]
        if "<sitemapindex" in r.text:
            queue += found
        else:
            out += found
    return out[:limit]


def crawl(start, limit=50, use_sitemap=True):
    """Read a site from one page on. Returns ({address: Page}, {address: clicks from the start}, addresses only in the sitemap)."""
    first = get(start)
    if first.status != 200:
        return OrderedDict(), {}, []
    home = urlsplit(first.url)
    below = home.path.rsplit("/", 1)[0] + "/"
    mine = lambda u: urlsplit(u).netloc == home.netloc and (urlsplit(u).path or "/").startswith(below)
    key = lambda u: (plain(urlsplit(u).path), urlsplit(u).query)
    found, depth, seen = OrderedDict(), {}, {key(first.url)}
    level, steps, ready = [first.url], 0, {first.url: first}

    def read(urls, steps):
        with ThreadPoolExecutor(6) as pool:
            for u, r in zip(urls, pool.map(lambda u: ready.get(u) or get(u), urls)):
                if r.status == 200 and "html" in r.header("Content-Type").lower() and mine(r.url) and len(found) < limit:
                    found[u] = Page(u, r.text, reply=r)
                    if steps is not None:
                        depth[u] = steps
                    yield found[u]

    while level and len(found) < limit:
        after = []
        for page in read(level[: limit - len(found)], steps):
            for n in page.doc.all("a", "area"):
                if not n.get("href"):
                    continue
                try:
                    u = page.full(n.get("href"))
                    ok = urlsplit(u).scheme in ("http", "https") and mine(u) and key(u) not in seen
                except ValueError:
                    continue
                if ok:
                    seen.add(key(u))
                    after.append(u)
        level, steps = after, steps + 1

    extra = []
    if use_sitemap:
        site = f"{home.scheme}://{home.netloc}"
        named = re.findall(r"(?im)^\s*sitemap\s*:\s*(\S+)", get(site + "/robots.txt").text)
        for sm in dict.fromkeys([urljoin(site, urlsplit(n).path) if is_local(site) else n for n in named] + [urljoin(first.url, "sitemap.xml"), site + "/sitemap.xml"]):
            for u in sitemap(sm):
                if is_local(site):
                    u = site + (urlsplit(u).path or "/")
                if mine(u) and key(u) not in seen:
                    seen.add(key(u))
                    extra.append(u)
        list(read(extra[: max(0, limit - len(found))], None))
    return found, depth, extra


def pages(items, limit=50, whole_site=False):
    """Pages from folders, files, addresses and sitemaps. Prints what could not be opened."""
    out = OrderedDict()
    for item in items:
        if len(out) >= limit:
            break
        if re.match(r"https?://", item):
            if re.search(r"\.xml(\.gz)?($|\?)", item):
                urls = sitemap(item)[:limit]
            elif whole_site:
                out.update(crawl(item, limit)[0])
                continue
            else:
                urls = [item]
            with ThreadPoolExecutor(6) as pool:
                for u, r in zip(urls, pool.map(get, urls)):
                    if r.status == 200:
                        out[u] = Page(u, r.text, reply=r)
                    else:
                        print(f"Could not open {u}: {r.error or r.status}")
        elif os.path.isdir(item):
            for folder, dirs, files in os.walk(item):
                dirs[:] = sorted(d for d in dirs if d not in SKIP)
                for f in sorted(files):
                    if f.lower().endswith((".html", ".htm")) and len(out) < limit:
                        name = os.path.join(folder, f)
                        out[name] = Page(name, read_file(name), root=item)
        elif os.path.isfile(item):
            out[item] = Page(item, read_file(item), root=os.path.dirname(item) or ".")
        else:
            print(f"Not found: {item}")
    if not out:
        sys.exit("No HTML pages found. If the site is built with a framework, start it and give me its address, such as http://localhost:3000")
    return list(out.values())[:limit]


def read_file(name):
    with open(name, encoding="utf-8", errors="replace") as f:
        return f.read()


# ---- robots.txt, the way Google reads it: the longest matching path wins, and Allow wins a tie ----

def encode(path):
    return re.sub(r"%[0-9a-fA-F]{2}", lambda m: m.group().upper(), quote(path, safe="/%:@!$&'()*+,;=~-._?#[]"))


def parse_robots(text):
    groups, group, rule = [], None, False
    for raw in text.lstrip("\ufeff").splitlines():
        key, colon, value = raw.split("#")[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if colon and key == "user-agent":
            if group is None or rule:
                group, rule = {"agents": [], "rules": []}, False
                groups.append(group)
            group["agents"].append(re.split(r"[/\s]", value.lower())[0])
        elif colon and key in ("allow", "disallow") and group is not None:
            rule = True
            if value:
                group["rules"].append((key, encode(value)))
    return groups


def matches(pattern, path):
    end = pattern.endswith("$")
    parts = (pattern[:-1] if end else pattern).split("*")
    if not path.startswith(parts[0]):
        return False
    at = len(parts[0])
    if len(parts) == 1:
        return not end or at == len(path)
    for part in parts[1:-1]:
        at = path.find(part, at)
        if at < 0:
            return False
        at += len(part)
    if end:
        return len(path) - len(parts[-1]) >= at and path.endswith(parts[-1])
    return path.find(parts[-1], at) >= 0


def blocked_by(groups, bot, url):
    """The Disallow rule that keeps a bot out, or None."""
    s = urlsplit(url)
    path = encode((s.path or "/") + (f"?{s.query}" if s.query else ""))
    mine = [g for g in groups if bot.lower() in g["agents"]] or [g for g in groups if "*" in g["agents"]]
    hits = [r for g in mine for r in g["rules"] if matches(r[1], path)]
    best = max(hits, key=lambda r: (len(r[1]), r[0] == "allow")) if hits else None
    return best[1] if best and best[0] == "disallow" else None


# ---- pictures ----

def picture_size(b):
    """(width, height) of a PNG, JPEG, GIF or WebP file, or None."""
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return int.from_bytes(b[6:8], "little"), int.from_bytes(b[8:10], "little")
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        if b[12:16] == b"VP8X":
            return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
        if b[12:16] == b"VP8L":
            n = int.from_bytes(b[21:25], "little")
            return (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
        return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if m == 0xFF:
                i += 1
            elif 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
            elif m == 1 or 0xD0 <= m <= 0xD9:
                i += 2
            else:
                i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    return None


# ---- printing ----

def cell(text, most=160):
    text = tidy(str(text)).replace("|", "\\|")
    return text if len(text) <= most else text[:most] + "…"


def table(head, rows):
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(cell(x) for x in r) + " |")


def report(results, word="to fix"):
    """results: [(Page, [(level, text)])]. FIX counts, CHECK and INFO do not. Prints the pages that need something."""
    for page, notes in results:
        notes = [n for n in notes if n[0] != "OK"]
        if notes:
            print(f"\n### {page.where}\n")
            for level, text in notes:
                print(f"- {level}: {text}")
    bad = sum(any(level == "FIX" for level, _ in notes) for _, notes in results)
    print(f"\n{len(results)} page{'' if len(results) == 1 else 's'} checked, {bad} {word}.")
