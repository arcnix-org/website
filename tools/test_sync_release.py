"""Offline tests for the website release sync."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sync_release as sync


class ReleaseSyncTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.data = root / "release.json"
        self.original = '{"version":"0.6.9","highlights":[{"anchor":{"en":"old-section"}}]}'
        self.data.write_text(self.original, encoding="utf-8")
        self.en, self.zh = root / "en", root / "zh-cn"
        self.en.mkdir()
        self.zh.mkdir()
        paths = patch.multiple(sync, RELEASE_DATA=self.data, EN_GUIDES=self.en, ZH_GUIDES=self.zh)
        paths.start()
        self.addCleanup(paths.stop)

    def run_sync(self, version, *args):
        with patch.object(sys, "argv", ["sync_release.py", "--skip-remote-check", "--version", version, *args]):
            self.assertEqual(sync.main(), 0)

    def test_same_version_older_and_dry_run_events_preserve_curated_content(self):
        self.run_sync("0.6.9")
        self.run_sync("0.6.8")
        self.run_sync("0.6.10", "--dry-run")
        self.assertEqual(self.data.read_text(encoding="utf-8"), self.original)
        self.assertFalse(list(self.data.parent.rglob("*.md")))

    def test_new_release_starts_with_no_assumptions_about_note_headings(self):
        for count in range(3):
            with self.subTest(existing_translations=count):
                version = f"0.6.{10 + count}"
                notes = [folder / f"release-0-6-{10 + count}.md" for folder in (self.en, self.zh)]
                for path in notes[:count]:
                    path.write_text("## Custom heading", encoding="utf-8")
                self.data.write_text(self.original, encoding="utf-8")
                self.run_sync(version)
                self.assertEqual(json.loads(self.data.read_text(encoding="utf-8")), {"version": version, "highlights": []})
                self.assertTrue(all(path.is_file() for path in notes))
                for path in notes[:count]:
                    self.assertEqual(path.read_text(encoding="utf-8"), "## Custom heading")

    def test_release_assets_must_be_unique_complete_and_match_checksums(self):
        version = "0.6.10"
        base = f"https://github.com/{sync.UPSTREAM_REPO}/releases/download/v{version}/"
        packages = [f"arcnix-v{version}-{suffix}" for suffix in sync.EXPECTED_ASSET_SUFFIXES]
        digest = "a" * 64
        assets = [
            {"name": name, "state": "uploaded", "size": 10, "digest": f"sha256:{digest}",
             "browser_download_url": base + name}
            for name in packages + ["SHA256SUMS"]
        ]
        sums = "".join(f"{digest}  {name}\n" for name in packages)
        with patch.object(sync, "http_get_text", return_value=sums):
            sync.verify_assets({"assets": assets}, version)
            for invalid in (assets[1:], assets + [assets[0]], assets + [assets[-1]]):
                with self.assertRaises(SystemExit):
                    sync.verify_assets({"assets": invalid}, version)
            for change in ({"size": 0}, {"state": "new"}, {"digest": "sha256:" + "b" * 64}):
                with self.subTest(change=change), self.assertRaises(SystemExit):
                    sync.verify_assets({"assets": [assets[0] | change, *assets[1:]]}, version)
