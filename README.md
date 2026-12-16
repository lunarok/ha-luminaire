# Luminaire

*[Lire en français](README.fr.md)*

A Home Assistant integration that turns several bulbs into one reliable light,
a **luminaire**:

- it takes into account what each bulb can do (light output, colour
  temperature range, colour or not, minimum level, behaviour when turning on);
- it sends the command to every bulb and **checks that each of them followed**,
  retrying the ones that did not.

> **Status: in development.** Version 0.0.x only sets up the repository and
> the configuration flow; the luminaire light itself arrives in 0.1.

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
