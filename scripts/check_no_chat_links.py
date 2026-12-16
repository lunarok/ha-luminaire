"""Refuse links to AI chat sessions in a pull request title, body or commits.

Reads the texts to check from stdin and fails if any of them contains a link
to a conversation, a session or a project on claude.ai, or a session trailer
line. Generic links to the product itself (https://claude.ai/code) are allowed.
"""

from __future__ import annotations

import re
import sys

FORBIDDEN = re.compile(
    r"claude\.ai/(?!code/?(?:[\s)\]\"'>]|$))[\w%-]"  # any deeper claude.ai path
    r"|^\s*Claude-Session:",
    re.IGNORECASE | re.MULTILINE,
)


def main() -> int:
    """Print every offending line and fail if there is one."""
    found = [
        line.strip() for line in sys.stdin.read().splitlines() if FORBIDDEN.search(line)
    ]
    for line in found:
        print(f"Forbidden chat link or session line: {line}", file=sys.stderr)
    if found:
        return 1
    print("No chat links found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
