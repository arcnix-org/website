"""Check the links that connect the generated pages, translations and media."""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree

import sync_release as sync

DIST = Path(__file__).resolve().parents[1] / "dist"
SITE = "https://arcnix.org"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.downloads = []
        self.ids = set()
        self.languages = {}
        self.canonical = None
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            href = attrs.get("href") or ""
            if "platform-download" in (attrs.get("class") or "").split() or "/releases/download/" in href:
                self.downloads.append(href)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "link" and attrs.get("rel") == "alternate":
            self.languages[attrs["hreflang"]] = attrs["href"]
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs["href"]
        self.links.extend(attrs[key] for key in ("src", "href", "poster") if attrs.get(key))


def check_downloads(release, pages):
    version = release.get("version")
    if not isinstance(version, str) or not sync.SEMVER_RE.fullmatch(version):
        raise SystemExit("Invalid release version in src/data/release.json")
    if "manifest" in release:
        names = sync.validate_manifest(release["manifest"], version)
    elif sync.legacy_release(version):
        names = {f"arcnix-v{version}-{suffix}" for suffix in sync.EXPECTED_ASSET_SUFFIXES}
    else:
        raise SystemExit(f"Missing release manifest for v{version}")

    base = f"https://github.com/{sync.UPSTREAM_REPO}/releases/download/v{version}/"
    expected = Counter(base + name for name in names | {"SHA256SUMS"})
    for path in ("/downloads/", "/zh-cn/downloads/"):
        actual = Counter(pages[path].downloads)
        if actual != expected:
            raise SystemExit(f"{path} missing {list((expected - actual).elements())}, "
                             f"unexpected or repeated {list((actual - expected).elements())}")


def main():
    pages = {"/" + p.relative_to(DIST).as_posix().removesuffix("index.html"): Page(p)
             for p in DIST.rglob("index.html")}
    sitemap = ElementTree.parse(DIST / "sitemap.xml")
    urls = {node.text for node in sitemap.findall(".//{*}loc")}
    assert urls == {SITE + path for path in pages}, "Sitemap and generated routes differ"
    for prefix in ("/", "/zh-cn/"):
        for route in ("", "workspace/", "operations/", "videos/", "downloads/",
                      "docs/", "docs/quick-start/", "docs/install/"):
            assert prefix + route in pages, prefix + route
    check_downloads(json.loads(sync.RELEASE_DATA.read_text(encoding="utf-8")), pages)
    for path, page in pages.items():
        english = path.removeprefix("/zh-cn") if path.startswith("/zh-cn/") else path
        assert page.canonical == SITE + path, path
        assert page.languages["en"] == SITE + english, path
        assert page.languages["zh-CN"] == SITE + "/zh-cn" + english, path
        for link in page.links:
            target = urlsplit(urljoin(SITE + path, link))
            if target.netloc != "arcnix.org":
                continue
            dest = unquote(target.path)
            if dest in pages:
                if target.fragment:
                    assert unquote(target.fragment) in pages[dest].ids, (path, link)
            else:
                assert (DIST / dest.lstrip("/")).is_file(), (path, link)
    print(f"Verified downloads, sitemap, translations and internal links on {len(pages)} pages")


if __name__ == "__main__":
    main()
