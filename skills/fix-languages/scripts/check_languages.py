#!/usr/bin/env python3
"""Check the language tags (hreflang) of a website in several languages.

Usage:
  python3 check_languages.py <folder | URL | sitemap URL> [more ...] [--site] [--max 100]

--site reads the whole site from one address on. Give it all languages, because
each page has to name the others.
Needs Python 3.8 or newer. No packages to install.
"""
import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from pages import Page, get, pages, plain, report

LANGUAGES = set("""
    aa ab ae af ak am an ar as av ay az ba be bg bi bm bn bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el en
    eo es et eu fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii ik io is it iu ja
    jv ka kg ki kj kk kl km kn ko kr ks ku kv kw ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb
    nd ne ng nl nn no nr nv ny oc oj om or os pa pi pl ps pt qu rm rn ro ru rw sa sc sd se sg si sk sl sm sn so sq
    sr ss st su sv sw ta te tg th ti tk tl tn to tr ts tt tw ty ug uk ur uz ve vi vo wa wo xh yi yo za zh zu""".split())
COUNTRIES = set("""
    ad ae af ag ai al am ao aq ar as at au aw ax az ba bb bd be bf bg bh bi bj bl bm bn bo bq br bs bt bv bw by bz
    ca cc cd cf cg ch ci ck cl cm cn co cr cu cv cw cx cy cz de dj dk dm do dz ec ee eg eh er es et fi fj fk fm fo
    fr ga gb gd ge gf gg gh gi gl gm gn gp gq gr gs gt gu gw gy hk hm hn hr ht hu id ie il im in io iq ir is it je
    jm jo jp ke kg kh ki km kn kp kr kw ky kz la lb lc li lk lr ls lt lu lv ly ma mc md me mf mg mh mk ml mm mn mo
    mp mq mr ms mt mu mv mw mx my mz na nc ne nf ng ni nl no np nr nu nz om pa pe pf pg ph pk pl pm pn pr ps pt pw
    py qa re ro rs ru rw sa sb sc sd se sg sh si sj sk sl sm sn so sr ss st sv sx sy sz tc td tf tg th tj tk tl tm
    tn to tr tt tv tw tz ua ug um us uy uz va vc ve vg vi vn vu wf ws ye yt za zm zw""".split())
COMMON = {  # small words that show the language of a text
    "en": "the and of to is for with you are this that from your we our", "de": "und der die das ist nicht mit für auf eine wir oder auch sie den",
    "fr": "le les des est une pour dans vous nous avec sur pas du et qui", "es": "el los las una para con por que del más como nuestro es y su",
    "it": "il gli della che per una con sono di è nostro del anche più nel", "pt": "os uma para com não que dos nosso você em mais do da são ao",
    "nl": "het een van en voor met niet zijn op je wij ook onze dat bij"}
OLD = {"iw": "he", "in": "id", "ji": "yi"}


def wrong(code):
    """What is wrong with a language code, or None."""
    c = code.lower()
    if c == "x-default":
        return None
    if "_" in c:
        return f'"{code}" needs a hyphen: {code.replace("_", "-")}'
    m = re.fullmatch(r"([a-z]{2})(?:-([a-z]{4}))?(?:-([a-z]{2}))?", c)
    if not m:
        return f'"{code}" is not a language code that Google supports. Use one like en or en-GB'
    if m[1] in OLD:
        return f'"{m[1]}" is an old code. Use {OLD[m[1]]}'
    if m[1] not in LANGUAGES:
        return f'"{m[1]}" is not a language.' + (" It is a country. Start with the language, like en-" + m[1].upper() if m[1] in COUNTRIES else "")
    if m[3] == "uk":
        return f'"{code}" is wrong. The code for the United Kingdom is GB: {m[1]}-GB'
    if m[3] and m[3] not in COUNTRIES:
        return f'"{m[3].upper()}" is not a country'
    return None


def spoken(page):
    """The language of the text, or None if it is short or not clear."""
    text = re.findall(r"[^\W\d_]+", page.doc.seen().lower())
    score = sorted(((sum(w in words.split() for w in text), code) for code, words in COMMON.items()), reverse=True)
    return score[0][1] if score[0][0] >= 6 and score[0][0] >= 2 * score[1][0] else None


def tags(page):
    """[(code, address, path)] of one page."""
    out = []
    for n in page.doc.rel("alternate"):
        if n.get("hreflang"):
            href = n.get("href")
            try:
                out.append((n.get("hreflang"), href, plain(urlsplit(page.full(href)).path)))
            except ValueError:
                out.append((n.get("hreflang"), href, ""))
    return out


def same(a, b):
    """A folder can sit deeper on the live site, so the end of the path is enough."""
    return a == b or (b != "/" and a.endswith(b))


def look(page, known):
    out, mine = [], tags(page)
    root = next((n for n in page.doc.all("html")), None)
    lang = root.get("lang") if root else ""
    if not lang:
        out.append(("FIX", "The <html> tag has no lang, so nobody can tell the language of the page"))
    elif wrong(lang.split("-")[0] or lang):
        out.append(("FIX", f'<html lang="{lang}"> is not a language code'))
    real = spoken(page)
    if lang and real and lang.split("-")[0].lower() in COMMON and lang.split("-")[0].lower() != real:
        out.append(("FIX", f'<html lang="{lang}">, but the text looks like "{real}"'))
    if not mine:
        named = sorted({p.where for p in known.values() for _, _, path in tags(p) if path == page.path and p is not page})
        if named:
            out.append(("FIX", f"It has no language tags, but these pages name it: {', '.join(named[:5])}. Both sides need the tags"))
        return out
    if page.url:
        away = {path: href for _, href, path in mine if path not in known and re.match(r"https?://", href)}
        with ThreadPoolExecutor(6) as pool:
            for path, r in zip(away, pool.map(get, away.values())):
                known[path] = Page(away[path], r.text, reply=r)
    codes = [c.lower() for c, _, _ in mine]
    for code, href, path in mine:
        if wrong(code):
            out.append(("FIX", wrong(code)))
        if not re.match(r"https?://", href):
            out.append(("FIX", f"The address for {code} must be complete, with https://. Now: {href or '(empty)'}"))
    for code in sorted({c for c in codes if codes.count(c) > 1}):
        if len({p for c, _, p in mine if c.lower() == code}) > 1:
            out.append(("FIX", f"{code} is there twice, with different addresses"))
    own = [c for c, _, path in mine if same(path, page.path) and c.lower() != "x-default"]
    if not own:
        out.append(("FIX", "The page does not name itself. Add a tag with its own language and address"))
    elif lang and all(c.split("-")[0].lower() != lang.split("-")[0].lower() for c in own):
        out.append(("FIX", f'<html lang="{lang}"> does not match its own language tag, {own[0]}'))
    for code, href, path in mine:
        other = known.get(path)
        if other and other.reply and other.reply.status != 200:
            out.append(("FIX", f"The {code} page does not open ({other.reply.error or other.reply.status}): {href}"))
            continue
        if other is None and page.root:
            out.append(("CHECK", f"The {code} page is not in this folder: {href}"))
            continue
        if other is None or other is page:
            continue
        if not any(same(page.path, p) or same(p, page.path) for _, _, p in tags(other)):
            out.append(("FIX", f"The {code} page does not link back to this page, so Google may ignore both: {other.where}"))
        if other.noindex():
            out.append(("FIX", f"The {code} page has a noindex: {other.where}"))
    canon = next((n.get("href") for n in page.doc.rel("canonical") if n.get("href")), "")
    if canon:
        path = plain(urlsplit(page.full(canon)).path)
        if not same(path, page.path) and any(path == p for _, _, p in mine):
            out.append(("FIX", f"The canonical address is another language: {canon}. Each language needs a canonical to itself"))
    else:
        out.append(("CHECK", "No canonical address. Give each language a canonical to itself"))
    if "x-default" not in codes:
        out.append(("CHECK", "No x-default. Add one for visitors whose language you don't have"))
    return list(dict.fromkeys(out))


def main():
    a = argparse.ArgumentParser(description="Check language tags (hreflang).")
    a.add_argument("where", nargs="+")
    a.add_argument("--site", action="store_true", help="read the whole site from this address on")
    a.add_argument("--max", type=int, default=100)
    o = a.parse_args()
    found = pages(o.where, o.max, o.site)
    known = {p.path: p for p in found}
    if not any(tags(p) for p in found):
        print("No language tags (hreflang) in these pages. You only need them if the same page exists in several languages.\nTags in a sitemap or in the server's headers are not read here.")
    report([(p, look(p, known)) for p in found])


if __name__ == "__main__":
    main()
