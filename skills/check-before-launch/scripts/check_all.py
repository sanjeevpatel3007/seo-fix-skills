#!/usr/bin/env python3
"""Run all checks on a website and print one list.

Usage:
  python3 check_all.py <URL | folder of HTML files> [--max 30] [--code <source folder>] [--short]

It uses the scripts of the other skills, so keep the skill folders side by side.
--code also looks for images without alt text in the source code, and for HTML
pages that the site does not link to.
--short prints only the overview.
Needs Python 3.8 or newer. No packages to install.
"""
import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from pages import crawl, get, is_local, pages, plain, report, table

SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run(skill, script, args):
    """(number of things to fix or None, the output)."""
    path = os.path.join(SKILLS, skill, "scripts", script)
    if not os.path.isfile(path):
        return None, "This skill is not installed next to check-before-launch."
    try:
        p = subprocess.run([sys.executable, path, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    except subprocess.TimeoutExpired:
        return None, "This check took longer than 5 minutes, so it was stopped."
    text = (p.stdout + "\n" + p.stderr).strip()
    if "Traceback" in p.stderr:
        return None, text
    if script == "check_links.py":
        m = re.search(r"^## Broken: (\d+)", text, re.M)
        return (int(m.group(1)) if m else 0 if "No broken links found" in text else None), text
    if script == "check_index.py":
        return (len(re.findall(r"^- PROBLEM", text, re.M)) if "## " in text else None), text
    m = re.findall(r", (\d+) to fix", text)
    if not m and "No images found" in text:
        return 0, text
    return (int(m[-1]) if m else None), text


def leftovers(page):
    """Things that belong to a site under construction."""
    out, d = [], page.doc
    text = d.seen().lower()
    for word in ("lorem ipsum", "dolor sit amet", "your text here", "coming soon", "under construction"):
        if word in text:
            out.append(("FIX" if word != "coming soon" else "CHECK", f"The text \"{word}\" is still on the page"))
            break
    for n in d.all("a", "img", "script", "link", "form"):
        to = n.get("href") or n.get("src") or n.get("action")
        if re.match(r"https?://(localhost|127\.0\.0\.1|0\.0\.0\.0)", to) and not (page.url and is_local(page.url) and urlsplit(to).netloc == urlsplit(page.url).netloc):
            out.append(("FIX", f"Line {n.line}: {to} only works on your computer"))
        elif page.url and page.url.startswith("https://") and n.tag != "a" and to.startswith("http://"):
            out.append(("FIX", f"Line {n.line}: {to} is not safe (http). Use https"))
    empty = [n for n in d.all("a") if n.get("href") == "#"]
    if empty:
        out.append(("CHECK", f"{len(empty)} links go nowhere (href=\"#\"), first on line {empty[0].line}"))
    if page.noindex():
        out.append(("CHECK", "It has a noindex, so Google won't show it. Is that on purpose?"))
    if not d.meta("viewport"):
        out.append(("FIX", "No viewport tag, so the page looks tiny on phones"))
    if not any(n.get("lang") for n in d.all("html")):
        out.append(("FIX", "The <html> tag has no lang"))
    return out


def whole_site(url):
    """Checks that need a live server."""
    out, s = [], urlsplit(url)
    site = f"{s.scheme}://{s.netloc}"
    missing = get(url.rsplit("/", 1)[0] + "/this-page-does-not-exist-404-test")
    if missing.status == 200:
        out.append(("FIX", "A wrong address answers 200 and not 404, so Google can't tell which pages are real"))
    if is_local(url):
        out.append(("INFO", "This is a copy on your computer. Run the check again on the live address"))
    elif s.scheme == "http":
        out.append(("FIX", "The address starts with http://. Turn on https"))
    elif get("http://" + s.netloc + (s.path or "/")).url.startswith("http://"):
        out.append(("FIX", "http:// does not lead to https://. Add a redirect"))
    icon = get(site + "/favicon.ico")
    if icon.status != 200 and not any("icon" in n.get("rel").lower() for n in pages([url])[0].doc.all("link")):
        out.append(("CHECK", "No favicon, the small icon in the browser tab and on Google"))
    return out


def main():
    a = argparse.ArgumentParser(description="Run all checks before a launch.")
    a.add_argument("where")
    a.add_argument("--max", type=int, default=30, help="most pages to check (default 30)")
    a.add_argument("--code", help="folder with the source code, for the check of images")
    a.add_argument("--short", action="store_true", help="only the overview")
    o = a.parse_args()
    live = bool(re.match(r"https?://", o.where))
    if live:
        found, _, _ = crawl(o.where, o.max)
        if not found:
            sys.exit(f"Could not read {o.where}")
        everything = list(found.values())
        all_ = [p.url for p in everything]
        start = all_[0]
    elif os.path.isdir(o.where):
        everything, all_, start = pages([o.where], o.max), [o.where], o.where
    else:
        sys.exit(f"Not a folder or an address: {o.where}")
    most = ["--max", str(o.max)]
    code = o.code or (None if live else o.where)

    jobs = [
        ("Can Google show the pages", "fix-not-on-google", "check_index.py", all_ if live else None),
        ("Links", "fix-broken-links", "check_links.py", [start, "--max-pages", str(o.max)]),
        ("Titles and descriptions", "fix-title-description", "check_titles.py", all_ + most),
        ("Headings", "fix-headings", "check_headings.py", all_ + most),
        ("Image alt text", "fix-image-alt", "find_images.py", [code] if code else None),
        ("Link previews", "fix-link-preview", "check_preview.py", all_ + most),
        ("Speed", "fix-slow-page", "check_speed.py", all_ + most),
        ("Schema", "fix-schema", "check_schema.py", all_ + most),
        ("Pages without links", "fix-hidden-pages", "find_hidden.py", [start]),
        ("AI search", "fix-ai-search", "check_ai.py", all_ if live else None),
        ("Languages", "fix-languages", "check_languages.py", all_ + most),
    ]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda j: run(*j[1:]) if j[3] else (None, ""), jobs))

    rest = [(p, leftovers(p)) for p in everything]
    if live:
        rest[0][1].extend(whole_site(start))
    if live and code and os.path.isfile(os.path.join(code, "index.html")):
        base = plain(urlsplit(start).path)
        seen = {"/" + p.path[len(base):].strip("/") if p.path.startswith(base) else p.path for p in everything}
        for p in pages([code], 500):
            if p.path not in seen and os.path.basename(p.path) != "404":
                rest.append((p, leftovers(p) + [("CHECK", "In the folder, but not found on the site. No page links to it, and it is not in the sitemap")]))
    left = sum(any(level == "FIX" for level, _ in notes) for _, notes in rest)
    ask = sum(any(level == "CHECK" for level, _ in notes) for _, notes in rest)

    print(f"# {o.where}\n\n{len(everything)} pages\n")
    rows = [("Leftovers from building the site", ", ".join([f"{left} to fix"] * bool(left) + [f"{ask} to look at"] * bool(ask)) or "OK", "")]
    for (name, skill, _, args), (n, _) in zip(jobs, results):
        if not args:
            state = "Skipped. Use --code with the source folder" if skill == "fix-image-alt" else "Skipped. It needs an address, not a folder"
        else:
            state = "Could not run, see below" if n is None else f"{n} to fix" if n else "OK"
        rows.append((name, state, skill))
    table(["Check", "Result", "Skill that fixes it"], rows)
    if o.short:
        return
    print("\n---\n\n# Leftovers from building the site")
    report(rest)
    for (name, skill, _, args), (n, text) in zip(jobs, results):
        if args and n != 0:
            print(f"\n---\n\n# {name}\n\n{text}")


if __name__ == "__main__":
    main()
