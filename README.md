# Luminaire

*[Lire en français](README.fr.md)*

A Home Assistant integration that turns several bulbs into one reliable light,
a **luminaire**:

- it takes into account what each bulb can do (light output, colour
  temperature range, colour or not, minimum level, behaviour when turning on);
- it sends the command to every bulb and **checks that each of them followed**,
  retrying the ones that did not.

> **Status: early versions (0.0.x).** The luminaire light works: one command
> per bulb, checks and retries, same level for every bulb, hidden bulbs. Test it
> on a non-critical group first.

## Roadmap

1. **0.1**: luminaire light, one command per bulb sent in parallel, checks and
   retries, same level for every bulb, intersection of the colour temperature
   ranges, hidden member bulbs, repairs, diagnostics.
2. **0.2**: split by light output (bulbs of different power), low-level mode,
   per-bulb settings (temperature offset, no transition when turning on,
   start level), power and energy estimates, continuous monitoring, taking over
   an existing Home Assistant light group (with a preview of what will change).
3. **0.3**: fast send through a radio group then per-bulb checks,
   `set_member_level` and `identify` actions.

## Installation

Through HACS, as a custom repository (`lunarok/ha-luminaire`, category
*Integration*), then *Settings > Devices & services > Add integration >
Luminaire*.

## Documentation

See [docs/en](docs/en/README.md).

## License

GPL-3.0
