"""Tests for the split of the brightness between bulbs."""

from __future__ import annotations

import pytest

from custom_components.luminaire.distribution import (
    BulbProfile,
    Distribution,
    distribute,
    effective_mode,
)

BIG = BulbProfile(flux=900)
SMALL = BulbProfile(flux=600)


def _round(levels: list[float | None]) -> list[float | None]:
    return [None if level is None else round(level, 3) for level in levels]


def test_same_level() -> None:
    """Same level gives the same fraction to every bulb."""
    assert _round(distribute(0.5, [BIG, SMALL], Distribution.SAME_LEVEL)) == [0.5, 0.5]


def test_same_flux_gives_equal_lumens() -> None:
    """Each bulb gives the same lumens: the big one is pushed less."""
    levels = distribute(0.5, [BIG, SMALL, SMALL], Distribution.SAME_FLUX)
    # Total 2100 lm, half = 1050 lm, 350 lm each.
    assert _round(levels) == [
        round(350 / 900, 3),
        round(350 / 600, 3),
        round(350 / 600, 3),
    ]


def test_same_flux_caps_and_redistributes() -> None:
    """At full brightness every bulb is at 100 %."""
    assert _round(distribute(1.0, [BIG, SMALL], Distribution.SAME_FLUX)) == [1.0, 1.0]
    # 90 % of 1500 = 1350 lm: 675 each would exceed 600, so small at 100 %,
    # big gives the remaining 750 lm.
    assert _round(distribute(0.9, [BIG, SMALL], Distribution.SAME_FLUX)) == [
        round(750 / 900, 3),
        1.0,
    ]


def test_auto_mode() -> None:
    """Auto uses same flux only when fluxes are known and differ."""
    assert effective_mode(Distribution.AUTO, [BIG, SMALL]) == Distribution.SAME_FLUX
    assert effective_mode(Distribution.AUTO, [BIG, BIG]) == Distribution.SAME_LEVEL
    assert (
        effective_mode(Distribution.AUTO, [BIG, BulbProfile()])
        == Distribution.SAME_LEVEL
    )
    assert (
        effective_mode(Distribution.SAME_FLUX, [BulbProfile()])
        == Distribution.SAME_LEVEL
    )


def test_min_level_clamps_without_low_level() -> None:
    """Without low level mode, every bulb stays on at its minimum."""
    weak = BulbProfile(min_level=0.1)
    assert _round(distribute(0.03, [weak, weak], low_level=False)) == [0.1, 0.1]


def test_low_level_turns_bulbs_off_from_the_end() -> None:
    """Below the minimums, the first bulbs carry the light alone."""
    weak = BulbProfile(min_level=0.1)
    # 3 bulbs at 5 % = 0.15 of one bulb: two bulbs at 7.5 %, still too low;
    # one bulb at 15 %.
    assert _round(distribute(0.05, [weak, weak, weak])) == [0.15, None, None]
    # 3 bulbs at 8 % = 0.24: two bulbs at 12 % are enough.
    assert _round(distribute(0.08, [weak, weak, weak])) == [0.12, 0.12, None]
    assert _round(distribute(0.5, [weak, weak, weak])) == [0.5, 0.5, 0.5]


def test_gamma() -> None:
    """A bulb with a curve gets the level that gives the wanted output."""
    curved = BulbProfile(gamma=2.0)
    assert _round(
        distribute(0.25, [curved, BulbProfile()], Distribution.SAME_LEVEL)
    ) == [0.5, 0.25]


def test_non_dimmable_bulbs_are_on() -> None:
    """Bulbs that cannot dim are simply on."""
    assert distribute(0.3, [BulbProfile(dimmable=False), BulbProfile()]) == [1.0, 0.3]


@pytest.mark.parametrize("fraction", [0.01, 0.2, 0.5, 0.77, 1.0])
def test_same_flux_keeps_total(fraction: float) -> None:
    """The total light is what was asked whenever no bulb is clamped."""
    bulbs = [BIG, SMALL, BulbProfile(flux=450, min_level=0.0)]
    levels = distribute(fraction, bulbs, Distribution.SAME_FLUX, low_level=False)
    total = sum(level * b.flux for level, b in zip(levels, bulbs, strict=True))  # type: ignore[operator]
    assert total == pytest.approx(fraction * 1950, abs=0.01 * 1950 + 1e-6)
