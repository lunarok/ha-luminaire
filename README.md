# Luminaire

*[Lire en français](README.fr.md)*

A Home Assistant integration that turns several bulbs into one reliable light,
a **luminaire**:

- it takes into account what each bulb can do (light output, colour
  temperature range, colour or not, minimum level, behaviour when turning on);
- it sends the command to every bulb and **checks that each of them followed**,
  retrying the ones that did not.

> **Status: 1.0.** Stable: the options and entities of this version are
> kept in later 1.x versions, or migrated automatically.

## Features

- Luminaire light: one command per bulb sent in parallel, or once through a
  radio group (Zigbee) when it is the same for every bulb, then each bulb is
  checked and retried.
- Brightness split: same level, same flux for bulbs of different power, low
  level mode.
- Per-bulb settings: light output or power, minimum level, dimming curve,
  temperature offset (one or two points), real temperature range, turn on
  without transition, start level, standby power, check delay.
- Colour temperature range: intersection, union, or union in white only;
  white-only bulbs in colour mode.
- Check delay learned from each bulb's answer time.
- Bulbs changed from elsewhere: restore, follow or ignore; unavailable bulbs.
- Repairs for bulbs that stay out of sync, events, diagnostics.
- Power and energy estimates.
- Hidden member bulbs; takeover of an existing light group with a preview;
  several luminaires with the same name in different areas.
- Actions: `resync`, `set_member_level`, `identify`.
- English and French.

## Roadmap

Next: settings suggested from the bulb model; a diagnostic card.

## Installation

Through HACS, as a custom repository (`lunarok/ha-luminaire`, category
*Integration*), then *Settings > Devices & services > Add integration >
Luminaire*.

## Documentation

See [docs/en](docs/en/README.md).

## License

GPL-3.0
