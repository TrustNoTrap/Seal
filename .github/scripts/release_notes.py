#!/usr/bin/env python3
"""Build the GitHub release body, with SHA-256 checksums embedded in the notes."""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
from pathlib import Path

ABI_ORDER = ["arm64-v8a", "armeabi-v7a", "universal", "x86_64", "x86"]
ABI_LABELS = {
    "arm64-v8a": "arm64-v8a (recommended)",
    "armeabi-v7a": "armeabi-v7a (32-bit ARM)",
    "universal": "universal (all ABIs)",
    "x86_64": "x86_64 (emulators / ChromeOS)",
    "x86": "x86 (32-bit emulators)",
}


def changelog_section(path: Path, version: str) -> str:
    """Return the changelog body for *version*, without its heading."""
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"^## \[v?{re.escape(version)}\](?:\[[^\]]*\])?[^\n]*\n(.*?)(?=^## \[|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(text)
    return match.group(1).strip() if match else ""


def abi_for(name: str) -> str | None:
    for abi in ABI_ORDER:
        if f"-{abi}-" in name:
            return abi
    return None


def version_code(aapt2: Path | None, apk: Path) -> str | None:
    if aapt2 is None:
        return None
    try:
        output = subprocess.run(
            [str(aapt2), "dump", "badging", str(apk)],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    match = re.search(r"versionCode='(\d+)'", output)
    return match.group(1) if match else None


def apk_row(aapt2: Path | None, apk: Path) -> tuple[str, str, float, str | None, str]:
    data = apk.read_bytes()
    return (
        abi_for(apk.name) or "other",
        apk.name,
        len(data) / (1024 * 1024),
        version_code(aapt2, apk),
        hashlib.sha256(data).hexdigest().upper(),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--apk-dir", required=True, type=Path)
    parser.add_argument("--changelog", default="CHANGELOG.md", type=Path)
    parser.add_argument("--cert", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--prerelease", default="false")
    parser.add_argument("--aapt2", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    apks = sorted(args.apk_dir.glob("*.apk"))
    if not apks:
        raise SystemExit(f"No APKs found in {args.apk_dir}")

    rows: list[tuple[str, str, float, str | None, str]] = []
    for abi in ABI_ORDER:
        apk = next((path for path in apks if abi_for(path.name) == abi), None)
        if apk is not None:
            rows.append(apk_row(args.aapt2, apk))

    # Never silently drop an APK, even if it does not match a known ABI.
    seen = {row[1] for row in rows}
    rows.extend(apk_row(args.aapt2, apk) for apk in apks if apk.name not in seen)

    section = changelog_section(args.changelog, args.version)
    if not section:
        section = (
            f"See [CHANGELOG.md](https://github.com/{args.repo}/blob/main/CHANGELOG.md) "
            "for the full list of changes."
        )

    lines = [
        f"Seal **{args.version}** — signed release built from commit "
        f"[`{args.commit[:8]}`](https://github.com/{args.repo}/commit/{args.commit}).",
        "",
    ]
    if args.prerelease == "true":
        lines += ["> This is a pre-release.", ""]
    if section:
        lines += ["## What's new", "", section, ""]
    lines += ["## Downloads", "", "Requires Android 7.0 (API 24) or newer.", ""]
    lines += ["| APK | Size | Version code | SHA-256 |", "| --- | ---: | ---: | --- |"]
    for abi, name, size_mb, code, digest in rows:
        label = ABI_LABELS.get(abi, name)
        version_cell = f"`{code}`" if code else "—"
        lines.append(
            f"| **{label}**<br>`{name}` | {size_mb:.1f} MB | {version_cell} | `{digest}` |"
        )

    lines += [
        "",
        "## Verification",
        "",
        "All APKs are signed with the fork release key:",
        "",
        f"- Certificate SHA-256: `{args.cert}`",
        "- Signature scheme: APK Signature Scheme v2",
        "- Unit tests and lint run as part of the release workflow",
        "",
        "Verify an APK with:",
        "",
        "```sh",
        f"apksigner verify --verbose --print-certs {rows[0][1]}",
        "```",
        "",
        "## Notes",
        "",
        "- The package ID is still `com.junkfood.seal`, so this build cannot be installed "
        "alongside the official Seal app and cannot be published under that ID.",
        "- The manifest requests `MANAGE_EXTERNAL_STORAGE` and `REQUEST_INSTALL_PACKAGES`. "
        "These are suitable for sideloading/F-Droid, but Google Play requires an approved use "
        "case.",
        "- Build, signing and verification instructions are in `RELEASE.md` in the repository.",
    ]

    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {args.output} with {len(rows)} APK(s) for {args.tag}")


if __name__ == "__main__":
    main()
