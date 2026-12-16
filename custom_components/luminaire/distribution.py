"""Split the luminaire's brightness between its bulbs.

Pure functions, no Home Assistant calls. Levels are fractions from 0 to 1.

- Same level: every bulb gives the same fraction of its own light output.
- Same flux: every bulb gives the same amount of light (lumens), so that bulbs
  of different power look alike; a bulb that cannot give its share is capped
  and the others make up for it. Bulbs without a known flux fall back to the
  same level for the whole luminaire.
- Low level: when the bulbs cannot all stay at or above their minimum level,
  bulbs are turned off from the end of the list, and the remaining ones give
  the light, rather than flickering at a level they cannot hold.

A per-bulb curve (gamma) turns the wanted light output into the level sent:
level = output ** (1 / gamma).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum


class Distribution(StrEnum):
    """How the light is split between bulbs."""

    AUTO = "auto"
    SAME_LEVEL = "same_level"
    SAME_FLUX = "same_flux"


@dataclass(frozen=True)
class BulbProfile:
    """What the split needs to know about a bulb."""

    dimmable: bool = True
    flux: float | None = None
    min_level: float = 0.01
    gamma: float = 1.0


def effective_mode(mode: Distribution, bulbs: Sequence[BulbProfile]) -> Distribution:
    """Return the mode actually used.

    Same flux needs every dimmable bulb's flux. Auto picks same flux only
    when the fluxes are known and differ.
    """
    fluxes = [b.flux for b in bulbs if b.dimmable]
    known = bool(fluxes) and all(f is not None and f > 0 for f in fluxes)
    if mode == Distribution.SAME_FLUX:
        return Distribution.SAME_FLUX if known else Distribution.SAME_LEVEL
    if mode == Distribution.AUTO and known and len(set(fluxes)) > 1:
        return Distribution.SAME_FLUX
    return Distribution.SAME_LEVEL


def _water_fill(total: float, capacities: list[float]) -> list[float]:
    """Share total in equal parts, capping each part at its capacity."""
    shares = [0.0] * len(capacities)
    open_ = set(range(len(capacities)))
    remaining = total
    while open_ and remaining > 1e-9:
        part = remaining / len(open_)
        full = {i for i in open_ if capacities[i] - shares[i] <= part}
        if not full:
            for i in open_:
                shares[i] += part
            break
        for i in full:
            remaining -= capacities[i] - shares[i]
            shares[i] = capacities[i]
        open_ -= full
    return shares


def _levels(outputs: list[float], bulbs: list[BulbProfile]) -> list[float]:
    return [
        min(1.0, max(b.min_level, out ** (1 / b.gamma) if out > 0 else 0.0))
        for out, b in zip(outputs, bulbs, strict=True)
    ]


def distribute(
    fraction: float,
    bulbs: Sequence[BulbProfile],
    mode: Distribution = Distribution.AUTO,
    low_level: bool = True,
) -> list[float | None]:
    """Return the level of each bulb for a luminaire brightness (0-1).

    None means the bulb is turned off. Bulbs that cannot dim get 1.0.
    """
    fraction = min(1.0, max(0.0, fraction))
    used = effective_mode(mode, bulbs)
    result: list[float | None] = [1.0 if not b.dimmable else None for b in bulbs]
    dimmable = [i for i, b in enumerate(bulbs) if b.dimmable]
    if not dimmable:
        return result

    def flux(i: int) -> float:
        return bulbs[i].flux if used == Distribution.SAME_FLUX else 1.0  # type: ignore[return-value]

    total = fraction * sum(flux(i) for i in dimmable)
    counts = list(range(len(dimmable), 0, -1)) if low_level else [len(dimmable)]
    for count in counts:
        active = dimmable[:count]
        shares = _water_fill(total, [flux(i) for i in active])
        outputs = [share / flux(i) for share, i in zip(shares, active, strict=True)]
        profiles = [bulbs[i] for i in active]
        raw = [out ** (1 / b.gamma) for out, b in zip(outputs, profiles, strict=True)]
        if count == counts[-1] or all(
            level >= b.min_level - 1e-9 for level, b in zip(raw, profiles, strict=True)
        ):
            for i, level in zip(active, _levels(outputs, profiles), strict=True):
                result[i] = level
            break
    return result
