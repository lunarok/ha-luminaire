"""Check that manifest.json's version is higher than on the base branch.

Usage: python scripts/check_version_bump.py <base version> <head version>
"""

from __future__ import annotations

import sys

from awesomeversion import AwesomeVersion


def main() -> int:
    """Compare both versions."""
    base, head = AwesomeVersion(sys.argv[1]), AwesomeVersion(sys.argv[2])
    if head > base:
        print(f"Version bumped: {base} -> {head}.")
        return 0
    print(
        f"manifest.json version must be higher than {base} (found {head}). "
        "Bump it, or add the no-release label if this PR should not ship a release.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
