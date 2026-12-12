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
