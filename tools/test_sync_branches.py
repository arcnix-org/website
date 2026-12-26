"""Exercise the release PR step offline with real Git trees and a local gh stub."""
from itertools import takewhile
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest


WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/sync-release.yml"
BRANCH = "sync/release-v1.2.3"
REF = "refs/heads/" + BRANCH


def pr_step():
    # Execute the workflow's literal Bash block without a second copy of the logic.
    lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
    start = lines.index("      - name: Open release sync pull request")
    run = lines.index("        run: |", start) + 1
    block = takewhile(lambda line: not line.strip() or line.startswith("          "), lines[run:])
    return textwrap.dedent("\n".join(block))


class SyncBranchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.repo = root / "site"
        self.repo.mkdir()
        self.origin = root / "origin.git"
        self.calls = root / "calls"
        self.env = {
            "HOME": str(root), "PATH": str(root) + os.pathsep + os.environ["PATH"],
            "GIT_ALLOW_PROTOCOL": "file", "GIT_CONFIG_NOSYSTEM": "1",
            "GITHUB_REPOSITORY": "example/site", "GITHUB_REPOSITORY_OWNER": "example",
            "VERSION": "1.2.3",
        }
        gh = root / "gh"
        gh.write_text("""#!/bin/bash
set -eu
printf '%s\\n' "$@" >> "$HOME/calls"
case "$1 $2" in
  'api --method')
    [[ "$3 $4" == "GET repos/example/site/pulls" ]]
    echo "${OPEN_PR:-}" ;;
  'auth setup-git') ;;
  'api repos/example/site/pulls') echo "pr-created" ;;
  *) exit 99 ;;
esac
""", encoding="utf-8")
        gh.chmod(0o700)
        self.git("init", "--bare", str(self.origin))
        self.git("init", "-b", "main")
        self.git("remote", "add", "origin", str(self.origin))
        self.git("config", "user.name", "Test Editor")
        self.git("config", "user.email", "editor@example.com")
        data = self.repo / "src/data/release.json"
        data.parent.mkdir(parents=True)
        data.write_text('{"version":"1.2.2"}')
        self.git("add", ".")
        self.git("commit", "-m", "Previous release")
        self.main = self.git("rev-parse", "HEAD")
        self.git("push", "origin", "main")
        data.write_text('{"version":"1.2.3"}')
        self.notes = self.repo / "docs/guide/en/release-1-2-3.md"
        self.notes.parent.mkdir(parents=True)
        self.notes.write_text("Verified notes")
        self.git("add", ".")
        self.candidate = self.git("write-tree")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, text=True,
                              capture_output=True, check=True).stdout.strip()

    def remote(self, ref=REF):
        return self.git("--git-dir", str(self.origin), "rev-parse", ref)

    def seed_branch(self, *, edited=False):
        if edited:
            self.notes.write_text("Hand-edited notes")
            self.git("add", ".")
        head = self.git("commit-tree", self.git("write-tree"), "-p", self.main, "-m", "Earlier sync")
        self.git("push", "origin", f"{head}:{REF}")
        self.notes.write_text("Verified notes")
        self.git("add", ".")
        return head

    def sync(self, *, open_pr="", status=0):
        result = subprocess.run(["bash", "-c", pr_step()], cwd=self.repo, text=True,
                                capture_output=True, env=self.env | {"OPEN_PR": open_pr})
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertEqual(self.remote("refs/heads/main"), self.main)
        calls = self.calls.read_text(encoding="utf-8")
        self.assertIn("head=example:" + BRANCH, calls)
        self.assertIn("state=open", calls)
        return result.stdout, calls

    def assert_created(self, output, calls, head):
        self.assertEqual(output.count("pr-created"), 1)
        self.assertIn("head=" + BRANCH, calls)
        self.assertIn("Verified commit " + head, calls)
        self.assertEqual(self.remote(REF + "^{tree}"), self.candidate)

    def test_new_branch_pushes_the_verified_tree(self):
        output, calls = self.sync()
        self.assert_created(output, calls, self.remote())

    def test_open_pr_preserves_existing_edits(self):
        head = self.seed_branch(edited=True)
        output, calls = self.sync(open_pr="https://example.invalid/pull/1")
        self.assertIn("https://example.invalid/pull/1", output)
        self.assertNotIn("head=" + BRANCH, calls)
        self.assertNotIn("setup-git", calls)
        self.assertEqual(self.remote(), head)

    def test_matching_branch_reuses_its_commit(self):
        head = self.seed_branch()
        output, calls = self.sync()
        self.assert_created(output, calls, head)
        self.assertEqual(self.remote(), head)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.main)

    def test_different_branch_stops_without_overwriting_or_opening(self):
        head = self.seed_branch(edited=True)
        output, calls = self.sync(status=1)
        self.assertIn("differs from the verified site", output)
        self.assertNotIn("head=" + BRANCH, calls)
        self.assertEqual(self.remote(), head)
