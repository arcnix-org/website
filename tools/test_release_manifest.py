"""Exercise the release manifest contract without downloading binaries."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sync_release as sync


class ManifestTests(unittest.TestCase):
    def setUp(self):
        rows = [dict(platform=p["platform"], kind=p["kind"], target="x86_64-test",
                     name="arcnix-v1.2.3-" + p["suffix"], size=10, sha256="a" * 64)
                for p in sync.LEGACY]
        self.manifest = dict(schema=1, version="1.2.3", commit="d" * 40, packages=rows)
        self.packages = {row["name"]: (row["size"], row["sha256"]) for row in rows}

    def verified(self, manifest, corrupt=False, omit=False):
        text = json.dumps(manifest)
        expected = self.packages | {sync.MANIFEST: (len(text), hashlib.sha256(text.encode()).hexdigest())}
        sums = "".join(f"{sha}  {name}\n" for name, (_, sha) in expected.items())
        expected["SHA256SUMS"] = (len(sums), hashlib.sha256(sums.encode()).hexdigest())
        if omit:
            del expected[sync.MANIFEST]
        base = f"https://github.com/{sync.UPSTREAM_REPO}/releases/download/v1.2.3/"
        assets = [dict(name=name, state="uploaded", size=size, digest="sha256:" + sha,
                       browser_download_url=base + name) for name, (size, sha) in expected.items()]
        responses = {base + "SHA256SUMS": sums, base + sync.MANIFEST: text + (" " if corrupt else "")}
        with patch.object(sync, "http_get_text", side_effect=lambda url, accept: responses[url]):
            return sync.verify_assets({"assets": assets}, "1.2.3")

    def test_verified_manifest_and_published_bytes(self):
        self.assertEqual(self.verified(self.manifest), self.manifest)
        with self.assertRaises(SystemExit):
            self.verified(self.manifest, corrupt=True)
        with self.assertRaises(SystemExit):
            self.verified(self.manifest, omit=True)

    def test_reject_inconsistent_metadata_even_with_valid_manifest_digest(self):
        rows = self.manifest["packages"]
        for change in (dict(schema=2), dict(version="1.2.4"), dict(packages=rows[1:]),
                       dict(packages=rows + [rows[0]]), dict(packages=[rows[0] | dict(size=11), *rows[1:]]),
                       dict(packages=[rows[0] | dict(sha256="b" * 64), *rows[1:]])):
            with self.subTest(change=change), self.assertRaises(SystemExit):
                self.verified(self.manifest | change)

    def test_offline_sync_and_checks_require_a_matching_manifest_before_writing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data = root / "release.json"
            with patch.multiple(sync, RELEASE_DATA=data, EN_GUIDES=root / "en", ZH_GUIDES=root / "zh-cn"):
                sync.EN_GUIDES.mkdir()
                sync.ZH_GUIDES.mkdir()
                current = dict(version="1.2.3", highlights=["curated"])
                argv = ["sync_release.py", "--skip-remote-check", "--version", "1.2.3"]
                for guide in sync.guide_paths("1.2.3"):
                    guide.write_text("## Existing notes")
                for metadata in (current, current | {"manifest": self.manifest | {"packages": []}}):
                    data.write_text(json.dumps(metadata))
                    for args in ([], ["--check"]):
                        with patch.object(sys, "argv", argv + args), self.assertRaises(SystemExit):
                            sync.main()
                    self.assertEqual(json.loads(data.read_bytes()), metadata)
                valid = current | {"manifest": self.manifest}
                data.write_text(json.dumps(valid))
                with patch.object(sys, "argv", argv + ["--check"]):
                    self.assertEqual(sync.main(), 0)
                for metadata in (current, valid):
                    data.write_text(json.dumps(metadata))
                    with patch.object(sys, "argv", argv[:-1] + ["1.2.4"]), self.assertRaises(SystemExit):
                        sync.main()
                    self.assertEqual(json.loads(data.read_bytes()), metadata)
                    self.assertFalse(any(path.exists() for path in sync.guide_paths("1.2.4")))

    def test_backfill_once_preserving_editorial_data_and_reject_replacement(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / "release.json"
            current = dict(version="1.2.3", highlights=["curated"])
            data.write_text(json.dumps(current), encoding="utf-8")
            with (patch.object(sync, "RELEASE_DATA", data), patch.object(sys, "argv", ["sync_release.py"]),
                  patch.object(sync, "fetch_release", return_value={"tag_name": "v1.2.3"}),
                  patch.object(sync, "scaffold_guides", return_value=False),
                  patch.object(sync, "verify_assets", return_value=self.manifest) as verify):
                self.assertEqual(sync.main(), 0)
                self.assertEqual(json.loads(data.read_bytes()), current | {"manifest": self.manifest})
                with patch.object(sync, "save_release") as save:
                    self.assertEqual(sync.main(), 0)
                    save.assert_not_called()
                verify.return_value = None
                with self.assertRaises(SystemExit):
                    sync.main()

    def test_online_check_reports_verified_flags_without_rewriting_editorial_content(self):
        rows = self.manifest["packages"]
        for row in rows:
            row["features"] = ["copilot-local", "copilot-preview"] if row["platform"] == "macos-arm64" else []
        self.verified(self.manifest)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data, summary = root / "release.json", root / "summary.md"
            summary.write_text("Earlier step\n")
            original = json.dumps(dict(version="1.2.3", manifest=self.manifest, highlights=["curated"]))
            data.write_text(original)
            with (patch.multiple(sync, RELEASE_DATA=data, EN_GUIDES=root, ZH_GUIDES=root),
                  patch.object(sys, "argv", ["sync_release.py", "--check"]),
                  patch.object(sync, "fetch_release", return_value={"tag_name": "v1.2.3"}),
                  patch.object(sync, "verify_assets", return_value=self.manifest)):
                for path in sync.guide_paths("1.2.3"):
                    path.write_text("Hand-edited")
                self.assertEqual(sync.main(summary_path=str(summary)), 0)
                self.assertEqual(data.read_text(), original)
                for path in sync.guide_paths("1.2.3"):
                    self.assertEqual(path.read_text(), "Hand-edited")
            table = summary.read_text()
            self.assertTrue(table.startswith("Earlier step\n"))
            self.assertIn("| `macos-arm64` | `disk-image` | `copilot-local`, `copilot-preview` |", table)
            self.assertEqual(table.count("None selected"), 5)

    def test_old_manifests_do_not_imply_absent_features(self):
        table = sync.build_summary(self.verified(self.manifest))
        self.assertEqual(table.count("Not reported"), 6)
        self.assertNotIn("None selected", table)
        self.assertIn("/blob/" + self.manifest["commit"] + "/tools/release_targets.py", table)

    def test_malformed_features_are_rejected_online_and_offline(self):
        for features in (None, "chat", ["chat", "chat"], [1], [[]], [""], ["a|b"], ["a\nb"]):
            with self.subTest(features=features):
                self.manifest["packages"][0]["features"] = features
                with self.assertRaisesRegex(SystemExit, "Invalid build features"):
                    self.verified(self.manifest)
                with self.assertRaisesRegex(SystemExit, "Invalid build features"):
                    sync.download_names(dict(version="1.2.3", manifest=self.manifest))
