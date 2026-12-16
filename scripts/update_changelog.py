"""Insert a release's notes at the top of CHANGELOG.md.

Usage: python scripts/update_changelog.py <version> <date> < notes.md
The notes hold "## English" and "## Français" sections; they become
"### English" and "### Français" under a "## <version> - <date>" heading.
Does nothing if the version is already listed.
"""

from __future__ import annotations

from pathlib import Path
import sys

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"
MARKER = "<!-- releases -->"


def main() -> int:
    """Insert the notes after the marker line."""
    version, date = sys.argv[1], sys.argv[2]
    notes = sys.stdin.read().strip()
    text = CHANGELOG.read_text(encoding="utf-8")
    heading = f"## {version} - {date}"
    if f"## {version} " in text:
        print(f"{version} is already in CHANGELOG.md.")
        return 0
    shifted = "\n".join(
        "#" + line if line.startswith("#") else line for line in notes.splitlines()
    )
    entry = f"{MARKER}\n\n{heading}\n\n{shifted}\n"
    CHANGELOG.write_text(text.replace(MARKER, entry, 1), encoding="utf-8")
    print(f"Added {version} to CHANGELOG.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
