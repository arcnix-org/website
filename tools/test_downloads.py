"""Validate the committed package list and the actual links on both download pages."""
from pathlib import Path
import tempfile
import unittest

from check_site import Page, check_downloads
from sync_release import LEGACY


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(platform=p["platform"], kind=p["kind"], target="x86_64-test",
                          name="arcnix-v1.2.3-" + p["suffix"], size=10, sha256="a" * 64)
                     for p in LEGACY]
        self.manifest = dict(schema=1, version="1.2.3", commit="d" * 40, packages=self.rows)
        self.release = dict(version="1.2.3", manifest=self.manifest)
        self.urls = [f"https://github.com/arcnix-org/arcnix/releases/download/v1.2.3/{name}"
                     for name in [*(row["name"] for row in self.rows), "SHA256SUMS"]]

    def pages(self, urls, zh_urls=None):
        def parse(links):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "index.html"
                path.write_text("".join(f'<a href="{link}">Download</a>' for link in links), encoding="utf-8")
                return Page(path)
        return {"/downloads/": parse(urls), "/zh-cn/downloads/": parse(urls if zh_urls is None else zh_urls)}

    def test_malformed_manifest_is_rejected_even_when_html_matches_it(self):
        first, *others = self.rows
        bad = first | {"name": "incorrect-installer.exe"}
        for rows, urls in (
            ([bad, *others], [self.urls[0].replace(first["name"], bad["name"]), *self.urls[1:]]),
            (others, self.urls[1:]),
            (self.rows + [first], self.urls + [self.urls[0]]),
        ):
            with self.subTest(rows=rows), self.assertRaises(SystemExit):
                check_downloads(self.release | {"manifest": self.manifest | {"packages": rows}}, self.pages(urls))

    def test_each_locale_must_link_every_package_and_checksums_once(self):
        check_downloads(self.release, self.pages(self.urls))
        for invalid in (self.urls[:-1], self.urls[1:], self.urls + [self.urls[0]],
                        [url.replace("v1.2.3", "v1.2.2") for url in self.urls]):
            for en, zh in [(invalid, self.urls), (self.urls, invalid)]:
                with self.subTest(en=en, zh=zh), self.assertRaises(SystemExit):
                    check_downloads(self.release, self.pages(en, zh))

    def test_only_legacy_releases_can_omit_the_manifest(self):
        check_downloads({"version": "0.6.5"}, self.pages([url.replace("v1.2.3", "v0.6.5") for url in self.urls]))
        with self.assertRaises(SystemExit):
            check_downloads({"version": "1.2.3"}, self.pages(self.urls))
