#!/usr/bin/env python3
"""Check what can stop Google from showing a page.

Usage:
  python3 check_index.py <URL> [more URLs]

Looks at the server answer, redirects, robots.txt, noindex, the canonical
address, the sitemap and the text in the HTML. http://localhost works too.
Needs Python 3.8 or newer. No packages to install.
"""
import gzip
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import quote, urldefrag, urljoin, urlsplit, urlunsplit

AGENT = {"User-Agent": "Mozilla/5.0 (compatible; page-checker/1.0)"}
VALUED = {"max-snippet", "max-image-preview", "max-video-preview", "unavailable_after"}


class NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def get(url):
    """Return (status, headers, text). status 0 means no answer, and text says why."""
    try:
        r = urllib.request.build_opener(NoFollow).open(urllib.request.Request(url, headers=AGENT), timeout=20)
    except urllib.error.HTTPError as e:
        r = e
    except (OSError, ValueError) as e:
        return 0, None, str(getattr(e, "reason", e))
    with r:
        data = r.read(5_000_000)
        if data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
        try:
            text = data.decode(r.headers.get_content_charset() or "utf-8", "replace")
        except LookupError:
            text = data.decode("utf-8", "replace")
        return r.status if hasattr(r, "status") and r.status else r.code, r.headers, text


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.robots, self.canonicals, self.text, self.off = [], [], [], 0

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag in ("script", "style", "noscript", "template"):
            self.off += 1
        elif tag == "meta" and a.get("name", "").strip().lower() in ("robots", "googlebot"):
            name = a["name"].strip().lower()
            self.robots += [(d.strip(), f"{name} meta tag") for d in a.get("content", "").lower().split(",") if d.strip()]
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.canonicals.append(a.get("href", "").strip())

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template"):
            self.off = max(0, self.off - 1)

    def handle_data(self, data):
        if not self.off:
            self.text.append(data)


def header_rules(headers):
    out = []
    for value in headers.get_all("X-Robots-Tag") or []:
        bot = None
        for d in value.lower().split(","):
            d = d.strip()
            m = re.match(r"([a-z0-9_-]+)\s*:\s*(.*)$", d)
            if m and m.group(1) not in VALUED:
                bot, d = m.group(1), m.group(2).strip()
            if d and bot in (None, "googlebot"):
                out.append((d, "X-Robots-Tag header"))
    return out


# robots.txt the way Google reads it: the longest matching path wins, and Allow wins a tie.
def encode(path):
    return re.sub(r"%[0-9a-fA-F]{2}", lambda m: m.group().upper(), quote(path, safe="/%:@!$&'()*+,;=~-._?#[]"))


def parse_robots(text):
    groups, sitemaps, group, rule = [], [], None, False
    for raw in text.lstrip("\ufeff").splitlines():
        key, colon, value = raw.split("#")[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if not colon:
            continue
        if key == "user-agent":
            if group is None or rule:
                group, rule = {"agents": [], "rules": []}, False
                groups.append(group)
            group["agents"].append(re.split(r"[/\s]", value.lower())[0])
        elif key in ("allow", "disallow") and group is not None:
            rule = True
            if value:
                group["rules"].append((key, encode(value)))
        elif key == "sitemap" and value:
            sitemaps.append(value)
    return groups, sitemaps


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


def blocked_by(groups, url):
    """The Disallow rule that keeps Googlebot out, or None."""
    s = urlsplit(url)
    path = encode((s.path or "/") + (f"?{s.query}" if s.query else ""))
    mine = [g for g in groups if "googlebot" in g["agents"]] or [g for g in groups if "*" in g["agents"]]
    hits = [r for g in mine for r in g["rules"] if matches(r[1], path)]
    if not hits:
        return None
    best = max(hits, key=lambda r: (len(r[1]), r[0] == "allow"))
    return best[1] if best[0] == "disallow" else None


def same(a, b):
    a, b = urlsplit(urldefrag(a)[0]), urlsplit(urldefrag(b)[0])
    return (a.scheme, a.netloc.lower(), a.path or "/", a.query) == (b.scheme, b.netloc.lower(), b.path or "/", b.query)


def in_sitemap(named, page, local=False):
    """(sitemap address or None, True/False/None if the page is listed)."""
    s = urlsplit(page)
    site = f"{s.scheme}://{s.netloc}"
    tries = list(named) + [site + "/sitemap.xml"]
    first = s.path.strip("/").split("/")[0]
    if first and "." not in first:
        tries.append(f"{site}/{first}/sitemap.xml")  # project sites, such as name.github.io/project/
    opened, listed, budget = None, False, 25
    queue = list(dict.fromkeys(tries))
    while queue and budget:
        budget -= 1
        url = queue.pop(0)
        if urlsplit(url).scheme not in ("http", "https"):
            continue
        status, _, text = get(url)
        if status in (301, 302, 307, 308):
            continue
        if status != 200 or "<loc>" not in text:
            continue
        opened = opened or url
        locs = [u.strip().replace("&amp;", "&") for u in re.findall(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", text, re.S)]
        if "<sitemapindex" in text:
            queue += locs
        elif any(same(u, page) or (local and (urlsplit(u).path or "/") == (s.path or "/")) for u in locs):
            return url, True
    return opened, (None if queue else listed) if opened else None


def check(url):
    out = []
    say = lambda level, what, fix="": out.append((level, what, fix))
    host = urlsplit(url).hostname or ""
    local = host in ("localhost", "127.0.0.1", "::1") or host.endswith((".local", ".localhost", ".test"))
    if local:
        say("INFO", "This address is on your computer, so Google cannot reach it yet", "Check the live address too, once it is online.")

    status, headers, text = get(url)
    start, hops = url, 0
    while status in (301, 302, 303, 307, 308) and hops < 10 and headers.get("Location"):
        url, hops = urljoin(url, headers["Location"]), hops + 1
        status, headers, text = get(url)
    if hops:
        say("PROBLEM", f"It redirects to {url}", "Google shows the final address, not this one. Use the final address in links and in the sitemap. The checks below are for the final address.")
    if status == 0:
        say("PROBLEM", f"The page does not answer: {text}", "Check that the address is right and the site is online.")
        return start, out
    if status in (404, 410):
        say("PROBLEM", f"The server says {status}, not found", "Put the page back, or redirect the address to the right page.")
    elif status in (401, 403):
        say("CHECK", f"The server says {status}, no access", "It may only refuse this checker. Open the page in a private window. If it asks for a password there, Google cannot read it either.")
    elif status >= 500:
        say("PROBLEM", f"The server says {status}, server error", "Fix the error first. Google drops pages that keep failing.")
    elif status != 200:
        say("CHECK", f"The server says {status}", "Google expects 200 for a normal page.")
    else:
        say("OK", "The page opens (200)")

    s = urlsplit(url)
    r_status, _, r_text = get(f"{s.scheme}://{s.netloc}/robots.txt")
    named, rule = [], None
    if r_status == 200 and not r_text.lstrip().lower().startswith(("<!doctype", "<html")):
        groups, named = parse_robots(r_text)
        rule = blocked_by(groups, url)
        if rule:
            say("PROBLEM", f"robots.txt keeps Google out with \"Disallow: {rule}\"", "Remove or narrow this rule, if the page should be on Google.")
        else:
            say("OK", "robots.txt lets Google in")
    elif r_status >= 500 or r_status == 429:
        say("PROBLEM", f"robots.txt returns error {r_status}", "Google may stop visiting the whole site until this works.")
    elif r_status == 0:
        say("CHECK", "robots.txt could not be loaded", "Open it in a browser.")
    else:
        say("OK", "No robots.txt, so nothing is blocked there")

    if status == 200:
        p = Page()
        p.feed(text)
        rules = p.robots + header_rules(headers)
        no = [src for d, src in rules if d in ("noindex", "none")]
        if no:
            say("PROBLEM", "noindex tells Google to leave this page out (" + ", ".join(dict.fromkeys(no)) + ")", "Remove it, if the page should be on Google." + (" Google can only see that it is gone once robots.txt lets it in." if rule else ""))
        else:
            say("OK", "No noindex")

        link = re.findall(r"<([^>]+)>\s*;[^,]*rel=\"?canonical", headers.get("Link", ""), re.I)
        canon = list(dict.fromkeys(urljoin(url, c) for c in p.canonicals + link if c))
        if len(canon) > 1:
            say("PROBLEM", "There are different canonical addresses: " + ", ".join(canon), "Keep one, with the address of this page.")
        elif not canon:
            say("INFO", "No canonical address", "Fine for most pages. Add one if the same page opens at several addresses.")
        elif same(canon[0], url):
            say("OK", "The canonical address is this page")
        elif local and urlsplit(canon[0]).path == s.path:
            say("OK", f"The canonical address is the live version of this page: {canon[0]}")
        else:
            say("PROBLEM", f"The canonical address is another page: {canon[0]}", "This tells Google to show the other page. Change it to this page, unless this page is a copy.")

        count = len(re.findall(r"\w+", " ".join(p.text)))
        if count < 50:
            say("CHECK", f"Only {count} words in the HTML before JavaScript runs", "If the text is added by JavaScript, Google can read it late or miss it. Render it on the server. If the page is really this short, add useful content.")
        else:
            say("OK", f"{count} words of text in the HTML")

        where, listed = in_sitemap([urljoin(url, urlsplit(n).path) for n in named] if local else named, url, local)
        if not where:
            say("CHECK", "No sitemap found", "Add a sitemap.xml and name it in robots.txt. It helps Google find pages.")
        elif listed:
            say("OK", f"The page is in the sitemap: {where}")
        elif listed is None:
            say("INFO", f"The sitemap is large, so not all of it was read: {where}")
        else:
            say("CHECK", f"The page is not in the sitemap: {where}", "Add it, so Google finds it sooner.")
    return start, out


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__.strip())
    for url in sys.argv[1:]:
        if not re.match(r"https?://", url):
            url = "https://" + url
        start, out = check(url)
        bad = sum(x[0] == "PROBLEM" for x in out)
        print(f"## {start}\n")
        for level, what, fix in out:
            print(f"- {level}: {what}." + (f" {fix}" if fix else ""))
        print("\n" + (f"{bad} thing{'s' if bad > 1 else ''} can keep this page off Google." if bad else "Nothing here blocks Google. Google still decides by itself what to show.") + "\n")


if __name__ == "__main__":
    main()
