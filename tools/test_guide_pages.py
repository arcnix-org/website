"""Regression checks for bilingual guide navigation and versioned downloads."""
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest

from check_site import DIST

ROOT = Path(__file__).resolve().parents[1]


class GuidePage(HTMLParser):
    def __init__(self, route):
        super().__init__()
        self.in_aside = self.in_nav = self.in_article = False
        self.nav_count = 0
        self.nav_links = []
        self.current = []
        self.article_links = []
        self.descriptions = []
        self.feed((DIST / route.lstrip("/") / "index.html").read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and (attrs.get("name") == "description" or attrs.get("property") == "og:description"):
            self.descriptions.append(attrs["content"])
        if tag == "aside":
            self.in_aside = True
        if tag == "nav" and self.in_aside:
            self.in_nav = True
            self.nav_count += 1
        if tag == "article":
            self.in_article = True
        if tag == "a" and self.in_nav:
            self.nav_links.append(attrs["href"])
            if attrs.get("aria-current") == "page":
                self.current.append(attrs["href"])
        if tag == "a" and self.in_article:
            self.article_links.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "aside":
            self.in_aside = False
        if tag == "nav":
            self.in_nav = False
        if tag == "article":
            self.in_article = False


@unittest.skipUnless((DIST / "index.html").exists(), "run npm run build to check generated pages")
class GuideTests(unittest.TestCase):
    def test_download_descriptions(self):
        tag = "v" + json.loads((ROOT / "src/data/release.json").read_text())["version"]
        for path in ("/downloads/", "/zh-cn/downloads/"):
            page = GuidePage(path)
            self.assertEqual(len(page.descriptions), 2)
            for description in page.descriptions:
                self.assertIn(tag, description)

    def test_guide_navigation_and_downloads(self):
        for locale, docs in (("en", "/docs/"), ("zh-cn", "/zh-cn/docs/")):
            # Astro normalizes slugs, including nested index.md files. Use the emitted
            # routes for the exact URLs and count source files independently.
            output = DIST / docs.lstrip("/")
            guides = [docs + page.parent.relative_to(output).as_posix() + "/"
                      for page in output.rglob("index.html") if page.parent != output]
            sources = (ROOT / "docs/guide" / locale).rglob("*.md")
            self.assertEqual(len(guides), len(list(sources)))
            index = GuidePage(docs)
            self.assertCountEqual(index.article_links, guides)
            releases = [link for link in index.article_links if link.startswith(docs + "release-")]
            for route in guides:
                with self.subTest(route=route):
                    page = GuidePage(route)
                    self.assertEqual(page.nav_count, 1)
                    self.assertEqual(page.current, [route])
                    expected = [link for link in guides if link not in releases or link in releases[:5] or link == route]
                    self.assertCountEqual(page.nav_links, [docs, *expected, docs + "#releases"])
                    if route in releases:
                        version = route.removeprefix(docs + "release-").strip("/").replace("-", ".")
                        tag = "https://github.com/arcnix-org/arcnix/releases/tag/v" + version
                        self.assertEqual(page.article_links.count(tag), 1)
                        self.assertFalse(any(link.startswith(("/downloads/", "/zh-cn/downloads/"))
                                             for link in page.article_links))
