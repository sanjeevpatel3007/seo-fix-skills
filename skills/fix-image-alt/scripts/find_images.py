#!/usr/bin/env python3
"""Find images without useful alt text in the code of a website.

Usage:
  python3 find_images.py <folder | file> [more ...]

Reads HTML, JSX, TSX, Vue, Svelte, Astro, Markdown and common template files.
Needs Python 3.8 or newer. No packages to install. Nothing is sent anywhere.
"""
import os
import re
import sys

SKIP = {"node_modules", ".git", ".next", ".nuxt", ".svelte-kit", "dist", "build", "out", "vendor", "coverage", "__pycache__"}
CODE = (".html", ".htm", ".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte", ".astro", ".php", ".liquid", ".twig", ".njk", ".hbs", ".ejs", ".erb")
TEXT = (".md", ".mdx")
TAG = re.compile(r"<(img|Image|NuxtImg|NuxtPicture|amp-img)(?=[\s/>])")
NAMELIKE = re.compile(r"(^\S+\.(jpe?g|png|webp|gif|svg|avif)$)|(^(img|dsc|image|photo|picture|pic|screenshot|untitled|banner|icon|logo|chart|graph|diagram|figure|thumbnail|hero)?[\s_-]*\d*$)", re.I)


def blank(m):
    return re.sub(r"[^\n]", " ", m.group())


def end_of_tag(s, i):
    """Index just after the > that closes the tag, skipping quotes and {code}."""
    depth, q = 0, None
    while i < len(s):
        c = s[i]
        if q:
            if c == "\\" and depth:
                i += 1
            elif c == q:
                q = None
        elif c in "\"'" or (c == "`" and depth):
            q = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth = max(0, depth - 1)
        elif c == ">" and not depth:
            return i + 1
        i += 1
    return len(s)


def attributes(tag):
    """Attributes of one tag as {name: (style, value)}. style is text, code or none."""
    out, i, n = {}, 0, len(tag)
    while i < n:
        if tag[i] == "{":  # {...props} or a template tag
            j = close(tag, i)
            if "..." in tag[i:j]:
                out["..."] = ("code", tag[i:j])
            i = j
            continue
        m = re.compile(r"[^\s=>/\"'{}]+").match(tag, i)
        if not m:
            i += 1
            continue
        name, i = m.group(), m.end()
        eq = re.compile(r"\s*=\s*").match(tag, i)
        if not eq:
            out.setdefault(name, ("none", ""))
            continue
        i = eq.end()
        if i < n and tag[i] in "\"'":
            j = tag.find(tag[i], i + 1)
            j = n if j < 0 else j
            out.setdefault(name, ("text", tag[i + 1:j]))
            i = j + 1
        elif i < n and tag[i] == "{":
            j = close(tag, i)
            out.setdefault(name, ("code", tag[i + 1:j - 1].strip()))
            i = j
        else:
            m = re.compile(r"[^\s>]*").match(tag, i)
            out.setdefault(name, ("text", m.group()))
            i = m.end()
    return out


def close(s, i):
    depth, q = 0, None
    while i < len(s):
        c = s[i]
        if q:
            q = None if c == q else q
        elif c in "\"'`":
            q = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if not depth:
                return i + 1
        i += 1
    return len(s)


def problem(a, only_link):
    style, value = next((a[k] for k in ("alt", ":alt", "v-bind:alt", "[alt]") if k in a), (None, ""))
    if any(k in a for k in (":alt", "v-bind:alt", "[alt]")):
        return None
    if style is None:
        return "Cannot tell, alt may come from the code" if "..." in a else "No alt text"
    if style == "code":
        m = re.fullmatch(r"([\"'`])(.*)\1", value, re.S)
        if not m:
            return None
        value = m.group(2)
    if re.search(r"\{\{|\{%|<\?|<%|\$\{", value):
        return None
    value = value.strip()
    if not value:
        return "Empty alt, and it is the only thing in a link" if only_link else "empty"
    return "Alt is a file name or a plain word" if NAMELIKE.match(value) else None


def alone_in_link(s, start, end):
    """True if the image is the only content of the link around it."""
    before = s[max(0, start - 600):start]
    opened = max(before.rfind("<a "), before.rfind("<Link "))
    if opened < 0 or re.search(r"</(a|Link)\s*>", before[opened:]):
        return False
    tag_end = end_of_tag(before, opened)
    if re.search(r"aria-label\s*=", before[opened:tag_end]):
        return False
    after = re.split(r"</(?:a|Link)\s*>", s[end:end + 1500])[0]
    return not re.sub(r"<[^>]*>|\s", "", before[tag_end:] + after)


def scan(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        s = f.read()
    s = re.sub(r"<!--.*?-->|\{/\*.*?\*/\}", blank, s, flags=re.S)
    markdown = path.lower().endswith(TEXT)
    if markdown:
        s = re.sub(r"^(```|~~~).*?^\1", blank, s, flags=re.S | re.M)
        s = re.sub(r"`[^`\n]*`", blank, s)
    for m in TAG.finditer(s):
        end = end_of_tag(s, m.end())
        a = attributes(s[m.end():end].rstrip(">").rstrip("/"))
        src = next((a[k][1] for k in ("src", ":src", "data-src") if k in a), "")
        yield s.count("\n", 0, m.start()) + 1, src, problem(a, alone_in_link(s, m.start(), end))
    if markdown:
        for m in re.finditer(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)", s):
            alt = m.group(1).strip()
            yield s.count("\n", 0, m.start()) + 1, m.group(2), "No alt text" if not alt else "Alt is a file name or a plain word" if NAMELIKE.match(alt) else None


def files(items):
    for item in items:
        if os.path.isfile(item):
            yield item
        elif os.path.isdir(item):
            for root, dirs, names in os.walk(item):
                dirs[:] = sorted(d for d in dirs if d not in SKIP)
                for n in sorted(names):
                    if n.lower().endswith(CODE + TEXT) and not n.lower().endswith(".min.js"):
                        yield os.path.join(root, n)
        else:
            print(f"Not found: {item}", file=sys.stderr)


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__.strip())
    total, fix, empty = 0, [], []
    for path in files(sys.argv[1:]):
        for line, src, why in scan(path):
            total += 1
            row = (f"{path}:{line}", re.sub(r"\s+", " ", src)[:120].replace("|", "\\|") or "(set by code)", why)
            if why == "empty":
                empty.append(row)
            elif why:
                fix.append(row)
    if not total:
        sys.exit("No images found in the code here.")
    print(f"{total} images found, {len(fix)} to fix.")
    if fix:
        print("\n## Fix these\n\n| Where | Image | Problem |\n|---|---|---|")
        for r in fix:
            print("| " + " | ".join(r) + " |")
    if empty:
        print("\n## Empty alt text\n\nThis is right for decoration and wrong for an image that shows something. Look at each one.\n\n| Where | Image |\n|---|---|")
        for r in empty:
            print(f"| {r[0]} | {r[1]} |")


if __name__ == "__main__":
    main()
