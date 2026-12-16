"""Pick the version of the next release and write it to manifest.json.

Every merged pull request ships a release. If the version in manifest.json was
already released (its tag exists), the patch number is increased; otherwise
the manifest version is used as is, which lets a pull request choose a minor
or major bump by editing manifest.json.

Usage: git tag --list | python scripts/next_version.py
Prints the chosen version and updates manifest.json when it changed.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

MANIFEST = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "luminaire"
    / "manifest.json"
)


def next_version(current: str, tags: set[str]) -> str:
    """Return the first version from current upwards that has no tag yet."""
    major, minor, patch = (int(part) for part in current.split("."))
    while f"v{major}.{minor}.{patch}" in tags:
        patch += 1
    return f"{major}.{minor}.{patch}"


def main() -> int:
    """Read the tags from stdin, print the version and update the manifest."""
    tags = {line.strip() for line in sys.stdin if line.strip()}
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    version = next_version(manifest["version"], tags)
    if version != manifest["version"]:
        manifest["version"] = version
        MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
