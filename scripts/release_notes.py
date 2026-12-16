"""Check or extract the bilingual release notes of a pull request body.

The body must hold a "## English" and a "## Français" section, each with at
least one real line (not a heading, an HTML comment or an empty bullet).

Usage:
    python scripts/release_notes.py check   < body.md
    python scripts/release_notes.py extract < body.md   # prints the notes
"""

from __future__ import annotations

import re
import sys

SECTIONS = ("English", "Français")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
EMPTY_BULLET = re.compile(r"^\s*[-*]\s*(?:[-*]\s*)?$")
RULE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")


def split_sections(body: str) -> dict[str, list[str]]:
    """Return the lines of each level-2 section we care about."""
    body = COMMENT.sub("", body.replace("\r\n", "\n"))
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in body.split("\n"):
        if RULE.match(line):
            # A horizontal rule ends the notes (signatures, footers).
            current = None
            continue
        match = re.match(r"^##\s+(.+?)\s*$", line)
        if match and not line.startswith("###"):
            title = match.group(1)
            current = title if title in SECTIONS else None
            if current is not None:
                sections[current] = []
            continue
        if current is not None:
            sections[current].append(line)
    return sections


def clean(lines: list[str]) -> list[str]:
    """Drop empty bullets, and sub-headings left with no content under them."""
    kept = [line for line in lines if not EMPTY_BULLET.match(line)]
    result: list[str] = []
    for index, line in enumerate(kept):
        if line.startswith("###"):
            following = []
            for nxt in kept[index + 1 :]:
                if nxt.startswith("#"):
                    break
                following.append(nxt)
            if not any(item.strip() for item in following):
                continue
        result.append(line)
    text = "\n".join(result).strip()
    return text.split("\n") if text else []


def has_content(lines: list[str]) -> bool:
    """Tell whether a section holds at least one line that is not a heading."""
    return any(line.strip() and not line.startswith("#") for line in lines)


def main() -> int:
    """Run the requested command on the body read from stdin."""
    command = sys.argv[1] if len(sys.argv) > 1 else "check"
    sections = split_sections(sys.stdin.read())
    errors = [
        f'Section "## {name}" is missing or empty.'
        for name in SECTIONS
        if not has_content(clean(sections.get(name, [])))
    ]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    if command == "extract":
        parts = [
            f"## {name}\n\n" + "\n".join(clean(sections[name])) for name in SECTIONS
        ]
        print("\n\n".join(parts))
    else:
        print("Release notes OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
