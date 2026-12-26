"""Offline coverage of repeated release events and missing translations."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sync_release as sync


class TranslationRepairTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.data = root / "release.json"
        self.data.write_text(
            '{"version":"0.6.5","highlights":[{"label":{"en":"hand edited","zh-cn":"编辑"},'
            '"anchor":{"en":"release-highlights","zh-cn":"更新要点"}}]}',
            encoding="utf-8",
        )
        en, zh = root / "en", root / "zh-cn"
        en.mkdir()
        zh.mkdir()
        paths = patch.multiple(sync, RELEASE_DATA=self.data, EN_GUIDES=en, ZH_GUIDES=zh)
        paths.start()
        self.addCleanup(paths.stop)
        self.en, self.zh = sync.guide_paths("0.6.5")

    def sync(self, *args):
        with patch.object(sys, "argv", ["sync_release.py", "--skip-remote-check", "--version", "0.6.5", *args]):
            return sync.main()

    def test_repair_one_language_without_rewriting_its_peer_or_highlights(self):
        original = self.data.read_bytes()
        for existing, missing in ((self.en, self.zh), (self.zh, self.en)):
            with self.subTest(existing=existing):
                existing.write_text("---\norder: 42\n---\n\n## Hand-edited notes", encoding="utf-8")
                authored = existing.read_bytes()
                self.assertEqual(self.sync("--check"), 1)
                self.assertEqual(self.sync("--dry-run"), 0)
                self.assertFalse(missing.exists())
                self.assertEqual(self.sync(), 0)
                self.assertIn("order: 42", missing.read_text(encoding="utf-8"))
                if missing == self.en:
                    self.assertIn("## Release highlights", self.en.read_text(encoding="utf-8").splitlines())
                self.assertEqual(self.sync("--check"), 0)
                self.assertEqual(self.sync(), 0)
                self.assertEqual(self.data.read_bytes(), original)
                self.assertEqual(existing.read_bytes(), authored)
                existing.unlink()
                missing.unlink()

    def test_verified_event_can_rebuild_both_missing_notes(self):
        with (
            patch.object(sys, "argv", ["sync_release.py"]),
            patch.object(sync, "fetch_release", return_value={"tag_name": "v0.6.5", "body": "- Enable experimental Windows commands"}),
            patch.object(sync, "verify_assets", return_value=None) as verify,
            patch.object(sync, "fetch_changelog_bullets", return_value=["- 更新说明"]),
        ):
            self.assertEqual(sync.main(), 0)
            verify.assert_called_once()
        self.assertNotIn("experimental Windows commands", self.en.read_text(encoding="utf-8"))
        for page in (self.en, self.zh):
            markdown = page.read_text(encoding="utf-8")
            self.assertIn("(https://github.com/arcnix-org/arcnix/releases/tag/v0.6.5)", markdown)
            self.assertNotIn("/downloads/", markdown)
        self.assertIn("- 更新说明", self.zh.read_text(encoding="utf-8"))
