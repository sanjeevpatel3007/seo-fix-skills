"""Run with: python3 -m unittest discover tests"""
import contextlib
import functools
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


class WithServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=SITE))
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
        self.assertIn("5 pages checked, 4 to fix", out)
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


if __name__ == "__main__":
    unittest.main()
