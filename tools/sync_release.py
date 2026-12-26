"""Synchronize website release metadata and scaffold release notes from arcnix-org/arcnix."""
from __future__ import annotations

import argparse
import hashlib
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

MANIFEST = "release-manifest.json"
# Published versions before the manifest are immutable. Keep these downloads
# available and require their platform/kind pairs in all later releases.
LEGACY = json.loads((ROOT / "src/data/legacy-downloads.json").read_text(encoding="utf-8"))
EXPECTED_ASSET_SUFFIXES = tuple(item["suffix"] for item in LEGACY)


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


def legacy_release(version: str) -> bool:
    # 0.7.1 is the first version with a manifest in the website release history.
    return tuple(map(int, version.split("."))) < (0, 7, 1)


def verify_assets(release: dict, version: str) -> dict | None:
    tag = f"v{version}"
    base_url = f"https://github.com/{UPSTREAM_REPO}/releases/download/{tag}/"
    assets = {}
    for asset in release.get("assets", []):
        name = asset["name"]
        if name in assets:
            raise SystemExit(f"Release {tag} has a duplicate asset: {name}.")
        assets[name] = asset

    def checked(name):
        asset = assets.get(name)
        if (not asset or asset.get("state") != "uploaded"
                or type(asset.get("size")) is not int or asset["size"] <= 0
                or asset.get("browser_download_url") != base_url + name):
            raise SystemExit(f"Release {tag} has a missing or invalid download for {name}.")
        return asset

    checked("SHA256SUMS")
    checksums = {}
    for line in http_get_text(base_url + "SHA256SUMS", accept="text/plain").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match or match[2] in checksums:
            raise SystemExit(f"Release {tag} has an invalid SHA256SUMS file.")
        checksums[match[2]] = match[1]

    def verified(name):
        asset = checked(name)
        if name not in checksums or asset.get("digest") != f"sha256:{checksums[name]}":
            raise SystemExit(f"Release {tag} has a missing or mismatched checksum for {name}.")
        return asset

    if legacy_release(version) and MANIFEST not in assets and MANIFEST not in checksums:
        for suffix in EXPECTED_ASSET_SUFFIXES:
            verified(f"arcnix-{tag}-{suffix}")
        return None

    published = verified(MANIFEST)
    raw = http_get_text(base_url + MANIFEST, accept="application/json").encode("utf-8")
    if len(raw) != published["size"] or hashlib.sha256(raw).hexdigest() != checksums[MANIFEST]:
        raise SystemExit(f"Release {tag} manifest does not match its published bytes.")
    try:
        manifest = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Malformed release manifest for {tag}.") from exc
    names = validate_manifest(manifest, version)
    for item in manifest["packages"]:
        name = item["name"]
        asset = verified(name)
        if item["size"] != asset["size"] or item["sha256"] != checksums[name]:
            raise SystemExit(f"Manifest package disagrees with the release: {name}")
    if set(checksums) != names | {MANIFEST}:
        raise SystemExit(f"Release {tag} manifest disagrees with SHA256SUMS.")
    return manifest


def validate_manifest(manifest: dict, version: str) -> set[str]:
    """Check the same package contract during sync and on offline builds."""
    tag = f"v{version}"
    if (not isinstance(manifest, dict) or type(manifest.get("schema")) is not int
            or manifest["schema"] != 1 or manifest.get("version") != version
            or not isinstance(manifest.get("commit"), str)
            or not re.fullmatch("[a-f0-9]{40}", manifest["commit"])
            or not isinstance(manifest.get("packages"), list)):
        raise SystemExit(f"Invalid release manifest for {tag}.")

    seen = set()
    names = set()
    formats = {
        "installer": ("windows", "-setup.exe"), "portable": ("windows", ".zip"),
        "disk-image": ("macos", ".dmg"), "tarball": ("linux", ".tar.gz"),
    }
    for item in manifest["packages"]:
        if (not isinstance(item, dict) or type(item.get("size")) is not int or item["size"] <= 0
                or not isinstance(item.get("sha256"), str) or not re.fullmatch("[0-9a-f]{64}", item["sha256"])
                or not all(isinstance(item.get(key), str) for key in ("platform", "kind", "name", "target"))):
            raise SystemExit(f"Malformed manifest package for {tag}.")
        platform, kind = item["platform"], item["kind"]
        system, suffix = formats.get(kind, ("", ""))
        name = item["name"]
        if (not system or not re.fullmatch(system + "-[a-z0-9_]+", platform)
                or name != f"arcnix-{tag}-{platform}{suffix}"
                or not re.fullmatch("[a-z0-9_-]+", item.get("target", ""))
                or (platform, kind) in seen or name in names):
            raise SystemExit(f"Invalid or duplicate manifest package: {name}")
        if "features" in item:
            features = item["features"]
            if (not isinstance(features, list)
                    or not all(isinstance(f, str) and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]*", f)
                               for f in features)
                    or len(features) != len(set(features))):
                raise SystemExit(f"Invalid build features for {name}")
        names.add(name)
        seen.add((platform, kind))
    required = {(row["platform"], row["kind"]) for row in LEGACY}
    if not required <= seen:
        raise SystemExit(f"Release {tag} manifest is incomplete.")
    return names


def build_summary(manifest: dict) -> str:
    """Show the flags on verified packages without inferring product claims."""
    version, commit = manifest["version"], manifest["commit"]
    matrix = f"https://github.com/{UPSTREAM_REPO}/blob/{commit}/tools/release_targets.py"
    lines = [
        f"### Arcnix v{version} build features", "",
        "Check both translations against the packages below. "
        f"For unreported features, consult the [build matrix at the recorded commit]({matrix}) if available.", "",
        "| Platform | Package | Optional build features |", "|---|---|---|",
    ]
    for package in manifest["packages"]:
        features = package.get("features")
        if features is None:
            flags = "Not reported"
        else:
            flags = ", ".join(f"`{f}`" for f in features) or "None selected"
        lines.append(f"| `{package['platform']}` | `{package['kind']}` | {flags} |")
    return "\n".join(lines) + "\n"


def download_names(release: dict) -> set[str]:
    version = release.get("version")
    if not isinstance(version, str) or not SEMVER_RE.fullmatch(version):
        raise SystemExit("Invalid release version in src/data/release.json")
    if "manifest" in release:
        return validate_manifest(release["manifest"], version)
    if legacy_release(version):
        return {f"arcnix-v{version}-{suffix}" for suffix in EXPECTED_ASSET_SUFFIXES}
    raise SystemExit(f"Missing release manifest for v{version}")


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


def guide_paths(version: str) -> tuple[Path, Path]:
    filename = f"release-{version.replace('.', '-')}.md"
    return EN_GUIDES / filename, ZH_GUIDES / filename


def scaffold_guides(version: str, release: dict | None, dry_run: bool) -> bool:
    en_path, zh_path = guide_paths(version)
    if en_path.exists() and zh_path.exists():
        return False

    order = guide_order(en_path, zh_path)
    tag = f"v{version}"

    release_url = f"https://github.com/{UPSTREAM_REPO}/releases/tag/{tag}"
    # GitHub's generated PR list includes experiments disabled in the release.
    # Leave English highlights to the editor of the sync PR.
    zh_bullets = fetch_changelog_bullets(version) if release is not None and not zh_path.exists() else []
    if not zh_bullets:
        zh_bullets = [f"- 发布 {version} 版本更新，完整变更请查看 GitHub 发布说明。"]

    en_doc = (
        f"---\n"
        f'title: "Arcnix {version} release notes"\n'
        f'description: "Changes and downloads for Arcnix {version}."\n'
        f"order: {order}\n"
        f"---\n\n"
        "## Release highlights\n\n"
        "Choose the package for your operating system and processor under **Assets**.\n\n"
        f"[Download Arcnix {version} and view release notes on GitHub]({release_url})\n"
    )

    zh_doc = (
        f"---\n"
        f'title: "阿牛桌面 {version} 更新说明"\n'
        f'description: "阿牛桌面 {version} 版本更新内容与下载。"\n'
        f"order: {order}\n"
        f"---\n\n"
        f"## 更新要点\n\n"
        + "\n".join(zh_bullets)
        + f"\n\n[在 GitHub 下载阿牛桌面 {version} 并查看发布说明]({release_url})\n"
    )

    if not dry_run:
        if not en_path.exists():
            en_path.write_text(en_doc, encoding="utf-8", newline="\n")
        if not zh_path.exists():
            zh_path.write_text(zh_doc, encoding="utf-8", newline="\n")
    return True


def save_release(data: dict) -> None:
    RELEASE_DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8", newline="\n")


def main(*, summary_path: str | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Target stable version (e.g. 0.6.2 or v0.6.2). Defaults to latest GitHub release.")
    parser.add_argument("--check", action="store_true", help="Verify src/data/release.json matches the latest upstream stable release.")
    parser.add_argument("--skip-remote-check", action="store_true", help="Do not query GitHub API (requires --version).")
    parser.add_argument("--dry-run", action="store_true", help="Report what would change without writing files.")
    args = parser.parse_args()

    current = json.loads(RELEASE_DATA.read_text(encoding="utf-8"))
    current_version = current.get("version", "")

    manifest = None
    if args.skip_remote_check:
        if not args.version:
            raise SystemExit("--skip-remote-check requires --version")
        version = parse_version(args.version)
        release = None
        if current_version == version:
            # Checks and translation repairs must satisfy the built site's download contract.
            download_names(current)
    else:
        release = fetch_release(args.version)
        if release.get("draft") or release.get("prerelease"):
            print(f"Skipping draft/prerelease {release.get('tag_name')}.")
            return 0
        version = parse_version(release["tag_name"])
        manifest = verify_assets(release, version)
        if current_version == version and current.get("manifest") and current["manifest"] != manifest:
            raise SystemExit(f"Published manifest changed for existing release v{version}.")

    if manifest:
        summary = build_summary(manifest)
        print(summary)
        if summary_path and not args.dry_run:
            with open(summary_path, "a", encoding="utf-8") as stream:
                stream.write(summary)

    if args.check:
        if current_version != version:
            print(
                f"Website release metadata is out of date: local={current_version}, upstream={version}",
                file=sys.stderr,
            )
            return 1
        if manifest and current.get("manifest") != manifest:
            print("Website has not synced the published release manifest.", file=sys.stderr)
            return 1
        missing = [str(path) for path in guide_paths(version) if not path.is_file()]
        if missing:
            print(f"Missing release notes: {', '.join(missing)}", file=sys.stderr)
            return 1
        print(f"Website release metadata is in sync with {UPSTREAM_REPO} v{version}.")
        return 0

    if current_version == version:
        if manifest and not current.get("manifest") and not args.dry_run:
            current["manifest"] = manifest
            save_release(current)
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

    if args.skip_remote_check and not legacy_release(version):
        # Never reuse the previous version's manifest or create notes for an unusable release.
        manifest = current.get("manifest")
        if not isinstance(manifest, dict) or manifest.get("version") != version:
            raise SystemExit(f"Run without --skip-remote-check to fetch the manifest for v{version}.")
        validate_manifest(manifest, version)

    scaffolded = scaffold_guides(version, release, dry_run=args.dry_run)
    # Curated labels and heading anchors belong only to their original release.
    if not args.dry_run:
        updated = {"version": version, "highlights": []}
        if manifest:
            updated["manifest"] = manifest
        save_release(updated)
    prefix = "[dry-run] " if args.dry_run else ""
    print(f"{prefix}Updated website release metadata from v{current_version} to v{version} (scaffolded={scaffolded}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(summary_path=os.environ.get("GITHUB_STEP_SUMMARY")))
