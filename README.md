# Luminaire

*[Lire en français](README.fr.md)*

A Home Assistant integration that turns several bulbs into one reliable light,
a **luminaire**:

- it takes into account what each bulb can do (light output, colour
  temperature range, colour or not, minimum level, behaviour when turning on);
- it sends the command to every bulb and **checks that each of them followed**,
  retrying the ones that did not.

> **Status: 0.1.** The luminaire light works: one command
> per bulb, checks and retries, brightness split by light output for bulbs of
> different power, low level mode, hidden bulbs, taking over an
> existing group. Test it on a non-critical group first.

## Roadmap

Done: luminaire light, one command per bulb sent in parallel, checks and
retries, brightness split (same level, same flux, low level), per-bulb light
output, minimum level, curve, temperature offset, no transition when turning on
and start level, intersection of the colour temperature ranges,
hidden member bulbs, taking over an existing light group with a preview,
repairs for bulbs that stay out of sync, power and energy estimates,
bulbs changed from elsewhere (restore, follow or ignore), available bulbs,
diagnostics.

Next: union of the colour temperature ranges with colour bulbs reaching the
ends; fast send through a radio group then per-bulb
checks; `set_member_level` and `identify` actions.

## Installation

Through HACS, as a custom repository (`lunarok/ha-luminaire`, category
*Integration*), then *Settings > Devices & services > Add integration >
Luminaire*.

## Documentation

See [docs/en](docs/en/README.md).

## License

GPL-3.0
