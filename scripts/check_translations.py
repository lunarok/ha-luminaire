"""Check that strings.json, en.json and fr.json have exactly the same keys."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent / "custom_components" / "luminaire"
FILES = {
    "strings.json": ROOT / "strings.json",
    "en.json": ROOT / "translations" / "en.json",
    "fr.json": ROOT / "translations" / "fr.json",
}


def flatten(data: object, prefix: str = "") -> set[str]:
    """Return the dotted paths of every leaf in a nested dict."""
    if not isinstance(data, dict):
        return {prefix}
    keys: set[str] = set()
    for key, value in data.items():
        keys |= flatten(value, f"{prefix}.{key}" if prefix else key)
    return keys


def main() -> int:
    """Compare the key sets and report differences."""
    keys = {
        name: flatten(json.loads(path.read_text(encoding="utf-8")))
        for name, path in FILES.items()
    }
    reference = keys["strings.json"]
    ok = True
    for name, found in keys.items():
        for missing in sorted(reference - found):
            print(f"{name}: missing key {missing}")
            ok = False
        for extra in sorted(found - reference):
            print(f"{name}: unknown key {extra}")
            ok = False
    if ok:
        print(f"Translations OK ({len(reference)} keys).")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
