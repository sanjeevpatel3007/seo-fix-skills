"""Run with: python3 -m unittest discover tests"""
import contextlib
import functools
import gzip
import importlib.util
import io
import os
import sys
import tempfile
import threading
import unittest
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "examples", "sample-site")
EXPORT = os.path.join(ROOT, "examples", "search-console-export")
BEFORE = os.path.join(ROOT, "examples", "search-console-export-before")
SHARED = ["check-before-launch", "fix-ai-search", "fix-headings", "fix-hidden-pages", "fix-languages", "fix-link-preview", "fix-schema", "fix-slow-page"]
sys.path.insert(0, os.path.join(ROOT, "skills", "fix-link-preview", "scripts"))


def load(skill, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "skills", skill, "scripts", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


clicks = load("fix-low-clicks", "low_clicks")
titles = load("fix-title-description", "check_titles")
links = load("fix-broken-links", "check_links")
images = load("fix-image-alt", "find_images")
index = load("fix-not-on-google", "check_index")
import pages  # noqa: E402  the shared file, from the folder added above

preview = load("fix-link-preview", "check_preview")
headings = load("fix-headings", "check_headings")
lost = load("fix-lost-clicks", "lost_clicks")
speed = load("fix-slow-page", "check_speed")
schema = load("fix-schema", "check_schema")
hidden = load("fix-hidden-pages", "find_hidden")
ai = load("fix-ai-search", "check_ai")
languages = load("fix-languages", "check_languages")
launch = load("check-before-launch", "check_all")


def open_bytes(*path):
    with open(os.path.join(*path), "rb") as f:
        return f.read()


def open_text(*path):
    return open_bytes(*path).decode("utf-8")


def run(module, *args):
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["script", *args]), contextlib.redirect_stdout(out):
        module.main()
    return out.getvalue()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        moves = {"/old.html": (301, "/shop.html"), "/temp.html": (302, "/shop.html"), "/loop": (302, "/loop")}
        if self.path in moves:
            self.send_response(moves[self.path][0])
            self.send_header("Location", moves[self.path][1])
            self.end_headers()
        elif self.path == "/header.html":
            self.reply("<title>x</title>", ("X-Robots-Tag", "otherbot: noindex"), ("X-Robots-Tag", "googlebot: noindex, nofollow"))
        elif self.path == "/app.html":
            self.reply('<div id="root"></div><script src="/js/menu.js"></script>')
        elif self.path == "/packed.html":
            self.send_response(200)
            self.send_header("Content-Encoding", "gzip")
            self.end_headers()
            self.wfile.write(gzip.compress(os.urandom(4000).hex().encode()))
        elif self.path == "/start.html":
            self.reply('<a href="/old.html">a</a><a href="/temp.html">b</a><a href="/nope">c</a><a href="/teapot">d</a><a href="mailto:a@b.c">e</a>'
                       '<a href="#top">f</a><a href="/with space.html">g</a><a href="http://[bad">h</a><img src="/none.png">')
        elif self.path == "/teapot":
            self.send_error(403)
        elif self.path == "/with%20space.html":
            self.reply("fine")
        else:
            super().do_GET()

    def reply(self, html, *headers):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        for h in headers:
            self.send_header(*h)
        self.end_headers()
        self.wfile.write(html.encode())


class Quiet(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        """The scripts stop reading a file when they know enough. That is no error."""


class WithServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = Quiet(("127.0.0.1", 0), functools.partial(Handler, directory=SITE))
        cls.at = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_index_page_with_problems(self):
        out = run(index, self.at + "/blog/cold-brew.html")
        self.assertIn('PROBLEM: robots.txt keeps Google out with "Disallow: /blog/"', out)
        self.assertIn("PROBLEM: noindex", out)
        self.assertIn("2 things can keep", out)

    def test_index_canonical(self):
        self.assertIn("PROBLEM: The canonical address is another page", run(index, self.at + "/brew-guide.html"))

    def test_index_good_page(self):
        out = run(index, self.at + "/contact.html")
        self.assertIn("Nothing here blocks Google", out)
        self.assertIn("OK: The page is in the sitemap", out)
        self.assertIn("CHECK: The page is not in the sitemap", run(index, self.at + "/blog/cold-brew.html"))

    def test_index_redirect_missing_header_loop(self):
        self.assertIn("PROBLEM: It redirects to", run(index, self.at + "/old.html"))
        self.assertIn("404, not found", run(index, self.at + "/nothing"))
        out = run(index, self.at + "/header.html")
        self.assertIn("noindex tells Google to leave this page out (X-Robots-Tag header)", out)
        run(index, self.at + "/loop")

    def test_links_on_a_live_site(self):
        out = run(links, self.at + "/start.html", "--no-external")
        broken = out.split("## Broken")[1].split("\n## ")[0]
        for x in ("/nope", "/none.png", "http://[bad"):
            self.assertIn(x, broken)
        self.assertNotIn("space", broken)
        self.assertIn("/teapot", out.split("## Open these by hand")[1])
        moved = out.split("## Moved for good")[1]
        self.assertIn("/old.html", moved)
        self.assertNotIn("/temp.html", moved)

    def test_titles_from_an_address(self):
        out = run(titles, self.at + "/contact.html", self.at + "/nothing")
        self.assertIn("58/60 | Good", out)
        self.assertIn("Could not open", out)


class Offline(unittest.TestCase):
    def test_links_in_a_folder(self):
        out = run(links, SITE, "--no-external")
        self.assertIn("## Broken: 3", out)
        for x in ("brew-guid.html", "gift-cards.html", "coldbrew.png"):
            self.assertIn(x, out)

    def test_titles(self):
        out = run(titles, SITE)
        self.assertIn("7 pages checked, 5 to fix", out)
        self.assertIn("Same as another page", out)
        self.assertEqual(out.count("is another page:"), 1)
        for where, canonical, away in (("https://a.example/x", "https://a.example/x/", False), ("https://a.example/x", "/", True), ("https://a.example/", "https://a.example/index.html", False),
                                       ("site/x.html", "https://a.example/x", False), ("site/x/index.html", "https://a.example/x/", False), ("site/index.html", "https://a.example/", False),
                                       ("site/x.html", "https://a.example/", True), ("site/x.html", "", False)):
            self.assertEqual(titles.elsewhere(where, canonical), away, (where, canonical))
        for n, word in ((0, "Missing"), (19, "Too short"), (20, "Short"), (41, "Good"), (60, "Good"), (61, "Long"), (75, "Long"), (76, "Too long")):
            self.assertEqual(titles.judge("title", "x" * n), word)
        p = titles.Page()
        p.feed("<svg><title>Icon</title></svg><title>\n Tea &amp;  cake </title>")
        self.assertEqual([titles.tidy(t) for t in p.titles], ["Tea & cake"])

    def test_clicks(self):
        out = run(clicks, EXPORT)
        first = out.split("## Fix these first")[1]
        self.assertLess(first.index("brew-guide.html"), first.index("light-vs-dark-roast.html"))
        self.assertNotIn("french-press.html |", first)
        self.assertIn("- coffee to water ratio: 14,200 views", out)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "export.zip")
            with zipfile.ZipFile(path, "w") as z:
                for n in os.listdir(EXPORT):
                    z.write(os.path.join(EXPORT, n), n)
            self.assertEqual(run(clicks, path), out)

    def test_clicks_numbers_and_two_periods(self):
        for text, value in (("1,234", 1234), ("1.234.567", 1234567), ("9.1", 9.1), ("9,1", 9.1), ("12", 12), ("", 0)):
            self.assertEqual(clicks.number(text), value)
        with self.assertRaises(SystemExit):
            clicks.parse([["Top pages", "Last 3 months Clicks", "Previous 3 months Clicks"], ["https://a.example/", "1", "2"]])
        self.assertEqual(clicks.parse([["Seiten", "Klicks", "Impressionen", "CTR", "Position"], ["https://a.example/", "5", "1.000", "0,5%", "4,2"]]), [("https://a.example/", 5, 1000, 4.2)])

    def test_images(self):
        def look(code, ext=".tsx"):
            with tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "x" + ext)
                with open(path, "w") as f:
                    f.write(code)
                return [w for _, _, w in images.scan(path)]
        self.assertEqual(look('<img src="a.png">'), ["No alt text"])
        self.assertEqual(look("<Image src={a} onLoad={() => go(1 > 0)} alt={`Red ${x}`} />"), [None])
        self.assertEqual(look('<Image src={a} onLoad={() => go("}")} />'), ["No alt text"])
        self.assertEqual(look("<img {...props} />"), ["Cannot tell, alt may come from the code"])
        self.assertEqual(look("<img src='a' alt={''} />"), ["empty"])
        self.assertEqual(look('<a href="/"><img src="logo.svg" alt=""></a>', ".html"), ["Empty alt, and it is the only thing in a link"])
        self.assertEqual(look('<a href="/"><img src="logo.svg" alt=""> Home</a>', ".html"), ["empty"])
        self.assertEqual(look('<a href="/">Home</a><img src="x" alt="">', ".html"), ["empty"])
        self.assertEqual(look('<img :alt="name" src="x">', ".vue"), [None])
        self.assertEqual(look('<img alt="{{ product.title }}" src="x">', ".liquid"), [None])
        self.assertEqual(look("<!-- <img src=x> -->{/* <img /> */}"), [])
        self.assertEqual(look("![](a.png)\n![A red bike](b.png)\n`![](c.png)`\n```\n![](d.png)\n```\n", ".md"), ["No alt text", None])
        for alt in ("IMG_2041.jpg", "chart", "image 3", "photo", "12"):
            self.assertEqual(look(f'<img alt="{alt}" src=x>'), ["Alt is a file name or a plain word"], alt)
        for alt in ("Chart of sales by month", "Logo of Acme", "Photo by the lake"):
            self.assertEqual(look(f'<img alt="{alt}" src=x>'), [None], alt)

    def test_robots(self):
        def rule(text, path):
            return index.blocked_by(index.parse_robots(text)[0], "https://a.example" + path)
        self.assertEqual(rule("User-agent: *\nDisallow: /", "/x"), "/")
        self.assertIsNone(rule("User-agent: *\nDisallow:", "/x"))
        self.assertIsNone(rule("User-agent: *\nDisallow: /a\nAllow: /a/b", "/a/b/c"))
        self.assertIsNone(rule("User-agent: *\nDisallow: /a\nAllow: /a", "/a"))
        self.assertIsNone(rule("User-agent: *\nDisallow: /\n\nUser-agent: Googlebot\nDisallow: /x", "/y"))
        self.assertEqual(rule("User-agent: bingbot\nUser-agent: googlebot\nDisallow: /p", "/p/1"), "/p")
        self.assertEqual(rule("User-agent: *\nDisallow: /*.pdf$", "/a/b.pdf"), "/*.pdf$")
        self.assertIsNone(rule("User-agent: *\nDisallow: /*.pdf$", "/a/b.pdf?x=1"))
        self.assertEqual(rule("User-agent: *\nDisallow: /*?sort=", "/shop?sort=price"), "/*?sort=")
        self.assertEqual(rule("User-agent: *\nDisallow: /caf%c3%a9", "/café"), "/caf%C3%A9")


def site(**files):
    """A folder with small HTML files. a__b becomes a/b.html"""
    d = tempfile.TemporaryDirectory()
    for name, html in files.items():
        path = os.path.join(d.name, name.replace("__", os.sep) + ".html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
    return d


def look(module, html, *more):
    """What a checker says about one page."""
    with site(index=html) as d:
        page = pages.pages([d])[0]
        return [text for level, text in module.look(page, *more) if level == "FIX"]


class NewOffline(unittest.TestCase):
    def test_shared_file_is_the_same_everywhere(self):
        copies = {s: open_text(ROOT, "skills", s, "scripts", "pages.py") for s in SHARED}
        self.assertEqual(len(set(copies.values())), 1, "Copy your change of pages.py to: " + ", ".join(SHARED))

    def test_skill_files(self):
        listed = open_text(ROOT, "README.md")
        for s in sorted(os.listdir(os.path.join(ROOT, "skills"))):
            text = open_text(ROOT, "skills", s, "SKILL.md")
            self.assertTrue(text.startswith(f"---\nname: {s}\ndescription: "), s)
            about = text.split("description: ")[1].split("\n")[0]
            self.assertLessEqual(len(about), 1024, s)
            self.assertNotIn(": ", about, s)
            self.assertIn(f"skills/{s}/SKILL.md", listed, s)

    def test_plain_paths(self):
        for a, b in (("/", "/"), ("/index.html", "/"), ("/a/", "/a"), ("/a/index.html", "/a"), ("/a.html", "/a"), ("/my-index", "/my-index"), ("/caf%C3%A9", "/café")):
            self.assertEqual(pages.plain(a), b)

    def test_html(self):
        d = pages.Doc('<title>A &amp; B</title><svg><title>Icon</title></svg><p>One<br>two<img src=x></p><script>var a = "<h1>no</h1>"</script><!-- <h1>no</h1> --><h1>Yes</h1></div><p>last')
        self.assertEqual(d.title(), "A & B")
        self.assertEqual(d.seen(), "One two Yes last")
        self.assertEqual([n.text() for n in d.all("h1")], ["Yes"])

    def test_picture_size(self):
        self.assertEqual(pages.picture_size(open_bytes(SITE, "images", "share-card.png")), (1200, 630))
        self.assertEqual(pages.picture_size(open_bytes(SITE, "images", "farm.jpg")), (3000, 1700))
        self.assertEqual(pages.picture_size(b"RIFF\0\0\0\0WEBPVP8X" + b"\0" * 8 + b"\xaf\x04\0" + b"\x75\x02\0"), (1200, 630))
        self.assertIsNone(pages.picture_size(b"<svg></svg>"))
        self.assertIsNone(pages.picture_size(b"\xff\xd8\xff"))

    def test_robots(self):
        g = pages.parse_robots("User-agent: *\nDisallow: /blog/\nAllow: /blog/open\n\nUser-agent: GPTBot\nUser-agent: CCBot\nDisallow: /")
        self.assertEqual(pages.blocked_by(g, "GPTBot", "https://a.example/"), "/")
        self.assertEqual(pages.blocked_by(g, "ccbot", "https://a.example/x"), "/")
        self.assertIsNone(pages.blocked_by(g, "ClaudeBot", "https://a.example/"))
        self.assertEqual(pages.blocked_by(g, "ClaudeBot", "https://a.example/blog/x"), "/blog/")
        self.assertIsNone(pages.blocked_by(g, "ClaudeBot", "https://a.example/blog/open"))

    def test_preview(self):
        out = run(preview, SITE)
        self.assertIn("8 pages checked, 7 to fix", out)
        self.assertIn("og:image needs a full address that starts with https://. Now: /images/IMG_2041.png", out)
        self.assertNotIn("contact.html", out)

    def test_headings(self):
        out = run(headings, SITE)
        self.assertIn('h4 "Where our coffee comes from" comes right after an h1. Use h2', out)
        self.assertIn("8 pages checked, 2 to fix", out)
        self.assertEqual(look(headings, "<h1><img src=x alt='Shop'></h1><h2>a</h2><h3>b</h3><h2>c</h2>", {"Shop": 1}), [])
        self.assertEqual(look(headings, "<h1> </h1>", {}), ["Line 1: the h1 is empty"])

    def test_lost_clicks(self):
        out = run(lost, EXPORT, BEFORE)
        for part in ("french-press.html | 1,480 | 905 | 575 | Lower position (3.2 to 5.1)", "iced-coffee.html | 520 | 0 | 520 | No views any more", "Fewer views (24,100 to 14,900)", "Fewer people click (8.0% to 5.3%)"):
            self.assertIn(part, out)
        self.assertEqual(out.count("| https://"), 4)
        self.assertIn("No page lost many clicks", run(lost, BEFORE, BEFORE))
        with self.assertRaises(SystemExit):
            run(lost, EXPORT)

    def test_lost_clicks_one_export(self):
        head = "Top pages,{0} Clicks,{1} Clicks,{0} Impressions,{1} Impressions,{0} CTR,{1} CTR,{0} Position,{1} Position\n"
        for names, row in ((("Last 3 months", "Previous 3 months"), "10,90,900,1000,1%,9%,4,4.1"), (("Previous 3 months", "Last 3 months"), "90,10,1000,900,9%,1%,4.1,4")):
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "Pages.csv"), "w") as f:
                    f.write(head.format(*names) + "https://a.example/x," + row + "\n")
                out = run(lost, d)
            self.assertIn('Now is "Last 3 months Clicks"', out)
            self.assertIn("https://a.example/x | 90 | 10 | 80 | Fewer people click", out)

    def test_speed(self):
        out = run(speed, SITE)
        self.assertIn("images/farm.jpg is 523 KB. It is 3000 pixels wide and shown at 800", out)
        self.assertIn("the script js/menu.js stops the page until it is loaded. Add defer", out)
        self.assertIn("8 pages checked, 2 to fix", out)
        self.assertEqual(look(speed, '<head><script src="a.js" defer></script><script type="module" src="b.js"></script></head><script src="c.js"></script>', {}), [])
        for html, best in (('<img src="z" width="400" srcset="a 640w, b 828w, c 3840w">', "b"), ('<img src="z" srcset="a 1x, b 2x">', "b"), ('<img src="z" srcset="a 320w, b 640w">', "b"), ('<img src="z">', "z"),
                           ('<picture><source srcset="a.avif"><source srcset="w.webp"><img src="z"></picture>', "a.avif"), ('<img src="z" srcset="/i?w=1,h=2 1600w, /i?w=3 3000w">', "/i?w=1,h=2")):
            self.assertEqual(speed.choose(pages.Doc(html).all("img")[0])[0], best, html)
        self.assertEqual(look(speed, '<head><script src="old.js" nomodule></script></head>', {}), [])
        self.assertEqual(len(look(speed, '<h1>Hi</h1><img src="a.png" loading="lazy">', {})), 1)
        self.assertEqual(look(speed, "<p>" + "word " * 200 + '</p><img src="a.png" loading="lazy">', {}), [])

    def test_schema(self):
        out = run(schema, SITE)
        self.assertIn("8 pages checked, 2 to fix", out)
        self.assertIn("the schema code is broken", out)
        self.assertIn("ratingValue is 4.9 in Organization, but visitors can't see that", out)
        block = lambda code, text="": f'<script type="application/ld+json">{code}</script><p>{text}</p>'
        product = '{"@context":"https://schema.org","@type":"Product","name":"Tea","offers":{"@type":"Offer","price":"1299.00","priceCurrency":"USD"}}'
        for text in ("Only $1,299", "1.299,00 USD", "1 299,00 USD", "1.299 USD", "1299.00", "$1,299.00."):
            self.assertEqual(look(schema, block(product, text)), [], text)
        self.assertEqual(len(look(schema, block(product, "Only $11,299"))), 1)
        self.assertEqual(look(schema, block('{"@context":"https://schema.org","@type":"Product","name":"Tea"}')), ["Product has no offers or review or aggregateRating"])
        self.assertEqual(look(schema, block('{"@context":"https://schema.org","@graph":[{"@type":"WebSite","name":"a","url":"https://a.example/"},{"@type":["Article","NewsArticle"],"datePublished":"2027-01-31T08:00:00+01:00"}]}')), [])
        self.assertEqual(look(schema, block('{"@context":"https://schema.org","@type":"Article","datePublished":"31 January 2027"}')), ["datePublished should look like 2027-01-31. Now: 31 January 2027"])
        self.assertEqual(look(schema, block("[]") + block("7") + block('{"@context":"https://schema.org","@type":"FAQPage"}')), [])

    def test_hidden(self):
        out = run(hidden, SITE)
        self.assertIn("8 pages checked, 1 to fix", out)
        self.assertIn("wholesale.html", out.split("## No page links to these")[1])
        with site(index='<a href="a.html">a</a>', a='<a href="/b/">b</a>', b__index='<a href="../c">c</a>', c='<a href="d.html#x">d</a>', d="", e='<a href="f.html">f</a>', f="", g='<meta name="robots" content="noindex">') as d:
            out = run(hidden, d)
        self.assertIn("8 pages checked, 2 to fix", out)
        self.assertIn("e.html", out.split("## No page links")[1].split("##")[0])
        self.assertIn("f.html", out.split("## Only other hidden pages")[1].split("##")[0])
        self.assertIn("d.html", out.split("## More than 3 clicks")[1].split("Hidden with noindex")[0])

    def test_languages(self):
        for code in ("en", "en-GB", "EN-gb", "zh-Hant", "zh-Hant-TW", "pt-br", "x-default", "he", "nb"):
            self.assertIsNone(languages.wrong(code), code)
        for code in ("en-UK", "uk-UK", "us", "xx", "en_GB", "es-419", "en-EU", "iw", "english", "en-GB-x", ""):
            self.assertTrue(languages.wrong(code), code)
        out = run(languages, SITE)
        for part in ('"en-UK" is wrong. The code for the United Kingdom is GB: en-GB', "does not name itself", '<html lang="en">, but the text looks like "de"'):
            self.assertIn(part, out)
        for text, real in (("Fresh tea for you and your friends. The shop is open and we are here for you with the best of teas.", "en"), ("Hallo Welt", None),
                           ("Nous sommes une petite équipe et nous avons des cafés pour vous dans les Alpes, avec le sourire.", "fr"), ("Tea and tea " * 3, None)):
            self.assertEqual(languages.spoken(pages.Page("x", f"<p>{text}</p>", ".")), real, text)
        tags = '<link rel="alternate" hreflang="en" href="https://a.example/"><link rel="alternate" hreflang="de" href="https://a.example/de/"><link rel="alternate" hreflang="x-default" href="https://a.example/">'
        with site(index=f'<html lang="en">{tags}', de__index=f'<html lang="de">{tags}') as d:
            self.assertIn("2 pages checked, 0 to fix", run(languages, d))
        with site(index=f'<html lang="en">{tags}', de__index=f'<html lang="de"><link rel="canonical" href="https://a.example/">{tags}') as d:
            self.assertIn("The canonical address is another language", run(languages, d))
        with site(index=f'<html lang="en">{tags}', de__index='<html lang="de">') as d:
            out = run(languages, d)
        self.assertIn("The de page does not link back", out)
        self.assertIn("It has no language tags, but these pages name it", out)

    def test_launch(self):
        out = run(launch, SITE, "--short")
        for part in ("Leftovers from building the site | 1 to fix, 1 to look at", "Schema | 2 to fix", "Pages without links | 1 to fix", "Skipped. It needs an address"):
            self.assertIn(part, out)
        self.assertNotIn("Could not run", out)


class NewOnline(WithServer):
    def test_ai(self):
        out = run(ai, self.at + "/index.html")
        self.assertIn("| GPTBot | OpenAI | training | blocked |", out)
        self.assertIn("robots.txt keeps out OAI-SearchBot", out)
        self.assertIn("Not used for training: GPTBot", out)
        self.assertNotIn("keeps out GPTBot", out)
        out = run(ai, self.at + "/header.html")
        self.assertIn("noindex keeps the page out", out)
        self.assertIn("CHECK: Only 0 words of text", out)
        self.assertIn("words are in the HTML before JavaScript", run(ai, self.at + "/app.html"))

    def test_hidden_through_the_sitemap(self):
        out = run(hidden, self.at + "/index.html")
        self.assertIn("pages checked", out)
        self.assertNotIn("wholesale", out)

    def test_launch_on_a_running_site(self):
        out = run(launch, self.at + "/", "--code", SITE)
        self.assertRegex(out, r"wholesale.html\n\n- FIX: The text \"lorem ipsum\"")
        self.assertIn("In the folder, but not found on the site", out)
        self.assertEqual(out.count("not found on the site"), 1)
        self.assertNotIn("Errno", out)
        self.assertRegex(out, r"Can Google show the pages \| \d to fix")
        self.assertIn("This is a copy on your computer", out)
        self.assertNotIn("Could not run", out)

    def test_compressed_page_also_when_cut_off(self):
        whole, part = pages.get(self.at + "/packed.html"), pages.get(self.at + "/packed.html", limit=1000)
        self.assertEqual((whole.status, len(whole.text), part.status, part.size), (200, 8000, 200, 1000))
        self.assertGreater(len(part.text), 1000)

    def test_speed_and_preview_from_an_address(self):
        self.assertIn("farm.jpg is 523 KB", run(speed, self.at + "/about.html"))
        self.assertIn("og:image needs a full address", run(preview, self.at + "/shop.html"))
        self.assertIn("Could not open", run(headings, self.at + "/index.html", self.at + "/nothing"))


if __name__ == "__main__":
    unittest.main()
