"""Synchronize website release metadata and scaffold release notes from arcnix-org/arcnix."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RELEASE_DATA = ROOT / "src" / "data" / "release.json"
EN_GUIDES = ROOT / "docs" / "guide" / "en"
ZH_GUIDES = ROOT / "docs" / "guide" / "zh-cn"
UPSTREAM_REPO = "arcnix-org/arcnix"
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
ORDER_RE = re.compile(r"^order:\s*(\d+)\s*$", re.MULTILINE)
CHANGELOG_SECTION_RE = re.compile(r"^##\s+(\d+\.\d+\.\d+)\b[^\n]*\n(.*?)(?=^##\s+|\Z)", re.MULTILINE | re.DOTALL)

EXPECTED_ASSET_SUFFIXES = (
    "windows-amd64-setup.exe",
    "windows-amd64.zip",
    "macos-arm64.dmg",
    "macos-amd64.dmg",
    "linux-amd64.tar.gz",
    "linux-arm64.tar.gz",
)


def http_get_text(url: str, accept: str = "application/vnd.github+json") -> str:
    headers = {
        "Accept": accept,
        "User-Agent": "arcnix-website-sync",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token and urlsplit(url).hostname == "api.github.com":
        headers["Authorization"] = f"Bearer {token}"
    req = Request(url, headers=headers)
    with urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def fetch_release(version: str | None) -> dict:
    if version:
        tag = f"v{version.lstrip('v')}"
        url = f"https://api.github.com/repos/{UPSTREAM_REPO}/releases/tags/{tag}"
    else:
        url = f"https://api.github.com/repos/{UPSTREAM_REPO}/releases/latest"
    return json.loads(http_get_text(url))


def fetch_changelog_bullets(version: str) -> list[str]:
    url = f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/v{version}/CHANGELOG.md"
    try:
        text = http_get_text(url, accept="text/plain")
    except (HTTPError, URLError, OSError):
        return []
    for match in CHANGELOG_SECTION_RE.finditer(text):
        if match.group(1) == version:
            return [
                line.strip()
                for line in match.group(2).splitlines()
                if line.strip().startswith("- ")
            ]
    return []


def parse_version(raw: str) -> str:
    cleaned = raw.strip().lstrip("v")
    if not SEMVER_RE.match(cleaned):
        raise SystemExit(f"Expected a stable X.Y.Z version (no prerelease suffix), got: {raw!r}")
    return cleaned


def verify_assets(release: dict, version: str) -> None:
    tag = f"v{version}"
    assets = {asset["name"]: asset for asset in release.get("assets", [])}
    packages = {f"arcnix-{tag}-{suffix}" for suffix in EXPECTED_ASSET_SUFFIXES}
    expected = packages | {"SHA256SUMS"}
    missing = sorted(expected - assets.keys())
    if missing:
        raise SystemExit(f"Release {tag} is missing expected assets: {', '.join(missing)}")
    base_url = f"https://github.com/{UPSTREAM_REPO}/releases/download/{tag}/"
    for name in sorted(expected):
        asset = assets[name]
        if (
            asset.get("state") != "uploaded"
            or asset.get("size", 0) <= 0
            or asset.get("browser_download_url") != base_url + name
        ):
            raise SystemExit(f"Release {tag} has an invalid download for {name}.")

    checksums = {}
    for line in http_get_text(base_url + "SHA256SUMS", accept="text/plain").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match or match[2] in checksums:
            raise SystemExit(f"Release {tag} has an invalid SHA256SUMS file.")
        checksums[match[2]] = match[1]
    for name in sorted(packages):
        if name not in checksums or assets[name].get("digest") != f"sha256:{checksums[name]}":
            raise SystemExit(f"Release {tag} has a missing or mismatched checksum for {name}.")


def guide_order(en_path: Path, zh_path: Path) -> int:
    # A repaired translation should appear in the same position as its peer.
    for path in (en_path, zh_path):
        if path.is_file():
            match = ORDER_RE.search(path.read_text(encoding="utf-8"))
            if match:
                return int(match[1])
    max_order = 0
    for path in EN_GUIDES.glob("*.md"):
        match = ORDER_RE.search(path.read_text(encoding="utf-8"))
        if match:
            max_order = max(max_order, int(match.group(1)))
    return max_order + 1


def extract_github_bullets(body: str) -> list[str]:
    bullets: list[str] = []
    for raw in body.splitlines():
        line = raw.strip()
        if line.startswith(("* ", "- ")) and not line.startswith("**Full Changelog**"):
            bullets.append("- " + line[2:].strip())
    return bullets


def guide_paths(version: str) -> tuple[Path, Path]:
    filename = f"release-{version.replace('.', '-')}.md"
    return EN_GUIDES / filename, ZH_GUIDES / filename


def scaffold_guides(version: str, release: dict | None, dry_run: bool) -> bool:
    en_path, zh_path = guide_paths(version)
    if en_path.exists() and zh_path.exists():
        return False

    order = guide_order(en_path, zh_path)
    tag = f"v{version}"

    en_bullets = extract_github_bullets((release or {}).get("body") or "")
    if not en_bullets:
        en_bullets = [f"- Release {version} packages and updates. See the full GitHub release notes for details."]

    zh_bullets = fetch_changelog_bullets(version) if release is not None and not zh_path.exists() else []
    if not zh_bullets:
        zh_bullets = [f"- 发布 {version} 版本更新，完整变更请查看 GitHub 发布说明。"]

    en_doc = (
        f"---\n"
        f'title: "Arcnix {version} release notes"\n'
        f'description: "Changes and downloads for Arcnix {version}."\n'
        f"order: {order}\n"
        f"---\n\n"
        f"## Release highlights\n\n"
        + "\n".join(en_bullets)
        + f"\n\n[Download Arcnix {version}](/downloads/) · "
        f"[Full release notes on GitHub](https://github.com/{UPSTREAM_REPO}/releases/tag/{tag})\n"
    )

    zh_doc = (
        f"---\n"
        f'title: "阿牛桌面 {version} 更新说明"\n'
        f'description: "阿牛桌面 {version} 版本更新内容与下载。"\n'
        f"order: {order}\n"
        f"---\n\n"
        f"## 更新要点\n\n"
        + "\n".join(zh_bullets)
        + f"\n\n[下载阿牛桌面 {version}](/zh-cn/downloads/) · "
        f"[在 GitHub 查看完整发布说明](https://github.com/{UPSTREAM_REPO}/releases/tag/{tag})\n"
    )

    if not dry_run:
        if not en_path.exists():
            en_path.write_text(en_doc, encoding="utf-8", newline="\n")
        if not zh_path.exists():
            zh_path.write_text(zh_doc, encoding="utf-8", newline="\n")
    return True


def update_release_json(version: str, scaffolded: bool, dry_run: bool) -> bool:
    current = json.loads(RELEASE_DATA.read_text(encoding="utf-8"))
    if current.get("version") == version:
        return False

    updated = {
        "version": version,
        "highlights": (
            [
                {
                    "anchor": {"en": "release-highlights", "zh-cn": "更新要点"},
                    "label": {
                        "en": f"Read the Arcnix {version} release notes",
                        "zh-cn": f"查看阿牛桌面 {version} 更新要点",
                    },
                }
            ]
            if scaffolded
            else current.get("highlights", [])
        ),
    }
    if not dry_run:
        RELEASE_DATA.write_text(
            json.dumps(updated, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Target stable version (e.g. 0.6.2 or v0.6.2). Defaults to latest GitHub release.")
    parser.add_argument("--check", action="store_true", help="Verify src/data/release.json matches the latest upstream stable release.")
    parser.add_argument("--skip-remote-check", action="store_true", help="Do not query GitHub API (requires --version).")
    parser.add_argument("--dry-run", action="store_true", help="Report what would change without writing files.")
    args = parser.parse_args()

    current = json.loads(RELEASE_DATA.read_text(encoding="utf-8"))
    current_version = current.get("version", "")

    if args.skip_remote_check:
        if not args.version:
            raise SystemExit("--skip-remote-check requires --version")
        version = parse_version(args.version)
        release = None
    else:
        release = fetch_release(args.version)
        if release.get("draft") or release.get("prerelease"):
            print(f"Skipping draft/prerelease {release.get('tag_name')}.")
            return 0
        version = parse_version(release["tag_name"])
        verify_assets(release, version)

    if args.check:
        if current_version != version:
            print(
                f"Website release metadata is out of date: local={current_version}, upstream={version}",
                file=sys.stderr,
            )
            return 1
        missing = [str(path) for path in guide_paths(version) if not path.is_file()]
        if missing:
            print(f"Missing release notes: {', '.join(missing)}", file=sys.stderr)
            return 1
        print(f"Website release metadata is in sync with {UPSTREAM_REPO} v{version}.")
        return 0

    if current_version == version:
        # Without an upstream release or a local translation, there is no
        # source for reconstructing the current release's editorial content.
        has_source = release is not None or any(path.is_file() for path in guide_paths(version))
        if has_source and scaffold_guides(version, release, dry_run=args.dry_run):
            prefix = "[dry-run] " if args.dry_run else ""
            print(f"{prefix}Scaffold missing release notes for Arcnix v{version}.")
        else:
            print(f"Website is already on Arcnix v{version}.")
        return 0
    if current_version and tuple(map(int, current_version.split("."))) > tuple(map(int, version.split("."))):
        print(f"Website is already on a newer release (v{current_version}).")
        return 0

    scaffolded = scaffold_guides(version, release, dry_run=args.dry_run)
    changed = update_release_json(version, scaffolded=scaffolded, dry_run=args.dry_run)
    prefix = "[dry-run] " if args.dry_run else ""
    print(f"{prefix}Updated website release metadata from v{current_version} to v{version} (changed={changed}, scaffolded={scaffolded}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
