"""Tests for the repository scripts used by the CI and the release."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
TEMPLATE = (
    Path(__file__).resolve().parent.parent / ".github" / "pull_request_template.md"
).read_text(encoding="utf-8")


def _run(script: str, *args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )


def test_translations_match() -> None:
    """The shipped translation files have the same keys."""
    assert _run("check_translations.py").returncode == 0


def test_empty_template_is_refused() -> None:
    """The untouched PR template has no notes."""
    result = _run("release_notes.py", "check", stdin=TEMPLATE)
    assert result.returncode == 1
    assert "English" in result.stderr
    assert "Français" in result.stderr


def test_filled_notes_are_extracted() -> None:
    """Empty sub-sections are dropped from the extracted notes."""
    body = TEMPLATE.replace("### New\n\n-", "### New\n\n- Luminaire light.").replace(
        "### Nouveautés\n\n-", "### Nouveautés\n\n- Lumière luminaire."
    )
    result = _run("release_notes.py", "extract", stdin=body)
    assert result.returncode == 0, result.stderr
    assert "- Luminaire light." in result.stdout
    assert "- Lumière luminaire." in result.stdout
    assert "### Fixes" not in result.stdout
    assert "<!--" not in result.stdout


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("Add luminaire light\n\nCo-Authored-By: Someone <a@b.c>", 0),
        ("See https://claude.ai/chat/123", 1),
        ("Fix\n\nClaude-Session: https://example.com/x", 1),
    ],
)
def test_chat_links(text: str, code: int) -> None:
    """Chat links and session lines are refused, generic lines are not."""
    assert _run("check_no_chat_links.py", stdin=text).returncode == code


@pytest.mark.parametrize(
    ("base", "head", "code"),
    [("0.0.1", "0.0.2", 0), ("0.1.0", "0.1.0", 1), ("0.2.0", "0.1.9", 1)],
)
def test_version_bump(base: str, head: str, code: int) -> None:
    """The head version must be strictly higher."""
    assert _run("check_version_bump.py", base, head).returncode == code
