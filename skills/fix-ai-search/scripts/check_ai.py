#!/usr/bin/env python3
"""Check if AI search tools, such as ChatGPT, Claude and Perplexity, can read a page.

Usage:
  python3 check_ai.py <URL> [more URLs]

Reads robots.txt, the robots tags and the text in the HTML.
Needs Python 3.8 or newer. No packages to install.
"""
import re
import sys
from urllib.parse import urlsplit

from pages import Page, blocked_by, get, parse_robots, report, table

# "search" and "visit" bring readers. "training" only teaches a model, so blocking it is a free choice.
BOTS = [
    ("Googlebot", "Google, with AI Overviews and AI Mode", "search"),
    ("Bingbot", "Microsoft Bing and Copilot", "search"),
    ("OAI-SearchBot", "ChatGPT search", "search"),
    ("ChatGPT-User", "ChatGPT, when a user asks about a page", "visit"),
    ("Claude-SearchBot", "Claude search", "search"),
    ("Claude-User", "Claude, when a user asks about a page", "visit"),
    ("PerplexityBot", "Perplexity search", "search"),
    ("Perplexity-User", "Perplexity, when a user asks about a page", "visit"),
    ("GPTBot", "OpenAI", "training"),
    ("ClaudeBot", "Anthropic", "training"),
    ("Google-Extended", "Google Gemini", "training"),
    ("Applebot-Extended", "Apple", "training"),
    ("Meta-ExternalAgent", "Meta", "training"),
    ("CCBot", "Common Crawl", "training"),
]


def look(page, groups):
    out = []
    for name, owner, use in BOTS:
        rule = blocked_by(groups, name, page.url)
        if rule and use != "training":
            out.append(("FIX", f"robots.txt keeps out {name} ({owner}) with \"Disallow: {rule}\""))
    closed = [name for name, _, use in BOTS if use == "training" and blocked_by(groups, name, page.url)]
    if closed:
        out.append(("INFO", "Not used for training: " + ", ".join(closed) + ". This is your choice, and it doesn't stop AI search"))
    rules = ",".join(n.get("content").lower() for n in page.doc.all("meta") if n.get("name").lower() in ("robots", "googlebot"))
    rules += "," + ",".join(page.reply.headers.get_all("X-Robots-Tag") or []).lower()
    if page.noindex():
        out.append(("FIX", "noindex keeps the page out of Google and Bing, and so out of their AI answers"))
    if re.search(r"\bnosnippet\b(?!-)", rules.replace("data-nosnippet", "")) or re.search(r"max-snippet\s*:\s*0\b", rules):
        out.append(("FIX", "nosnippet or max-snippet:0 stops Google from using the text in AI Overviews and AI Mode"))
    count = len(re.findall(r"\w+", page.doc.seen()))
    if count < 50:
        if any(n.get("src") for n in page.doc.all("script")):
            out.append(("FIX", f"Only {count} words are in the HTML before JavaScript runs. Many AI tools don't run JavaScript, so they see an almost empty page"))
        else:
            out.append(("CHECK", f"Only {count} words of text. That is fine for a short page, such as a contact page"))
    else:
        out.append(("OK", f"{count} words of text in the HTML"))
    return out


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__.strip())
    results, sites = [], {}
    for url in sys.argv[1:]:
        if not re.match(r"https?://", url):
            url = "https://" + url
        r = get(url)
        if r.status != 200:
            print(f"Could not open {url}: {r.error or r.status}")
            continue
        site = "{0.scheme}://{0.netloc}".format(urlsplit(r.url))
        if site not in sites:
            t = get(site + "/robots.txt")
            real = t.status == 200 and not t.text.lstrip().lower().startswith(("<!doctype", "<html"))
            sites[site] = parse_robots(t.text) if real else []
            print(f"\n## robots.txt of {site}, for {urlsplit(r.url).path or '/'}\n")
            if t.status >= 500 or not t.status:
                print(f"It does not load ({t.error or t.status}). Fix this first, because many bots stay away until it works.\n")
            table(["Bot", "Who", "Used for", "This page"], [(b, who, use, "blocked" if blocked_by(sites[site], b, r.url) else "open") for b, who, use in BOTS])
            guide = get(site + "/llms.txt")
            print("\nllms.txt: " + ("found" if guide.status == 200 and "html" not in guide.header("Content-Type") else "none") + ". It is optional, and Google doesn't use it.")
        page = Page(url, r.text, reply=r)
        results.append((page, look(page, sites[site])))
    if not results:
        sys.exit(1)
    report(results)
    print("A firewall can block bots too. This script can't see that, so check the bot settings of your host or Cloudflare.")


if __name__ == "__main__":
    main()
