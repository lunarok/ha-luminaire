# Luminaire documentation

*[Version française](../fr/README.md)*

## Create a luminaire

*Settings > Devices & services > Add integration > Luminaire*, then:

| Field | Meaning | Default |
|---|---|---|
| Name | Name of the light, for example "Kitchen pendant" | |
| Bulbs | The lights that make up the luminaire (at least two) | |
| Hide the bulbs | Hide the bulbs so that only the luminaire shows up in dashboards and voice assistants | on |
| Check delay | Time to wait after each command (plus its transition) before checking each bulb | 5 s |
| Retries | How many times a bulb that did not follow is sent the command again | 2 |

Each luminaire is its own entry, so you can add, change (*Configure*) or remove
one without touching the others.

## What the luminaire does

- **One command per bulb, sent in parallel**, rather than one broadcast to a
  radio group: every bulb gets its own command.
- **Same level for every bulb** (light output and per-bulb curves come in a
  later version).
- **Colour temperature range**: the luminaire offers the range that *every*
  bulb can reach (the intersection), so it always looks even. A temperature is
  also clamped to each bulb's own range before it is sent. If the ranges do not
  overlap at all, the union is used.
- **Colour**: sent to colour bulbs only; white-only bulbs keep their
  temperature.
- **The luminaire reports what was asked**, not an average of the bulbs, and
  does not flip while a bulb is being corrected. This keeps automatic lighting
  integrations happy.

## Reliability: check and retry

After each command, the luminaire waits for the check delay (plus the
transition), then compares each bulb with what it was sent: on or off, and
brightness within 5 steps out of 255. A bulb that did not follow is sent the
command again, up to the number of retries.

- **Late commands**: a bulb that changes state against the last command shortly
  after it (for example a turn on that arrives after the turn off) is corrected.
- **Unavailable bulbs**: the luminaire stays usable with the others. A bulb that
  comes back gets the luminaire's state.
- A bulb still off target after the retries is **out of sync**: it is listed in
  the luminaire's `desynced` attribute, the *Bulbs out of sync* sensor turns on,
  and a `luminaire_member_desynced` event is fired. When it follows again, a
  `luminaire_member_resynced` event is fired.

## Hidden bulbs

With *Hide the bulbs*, the bulbs are hidden (by the integration) and kept hidden
if something shows them again, for example editing them elsewhere. They are
shown again when the luminaire is deleted or the option is turned off, unless
another luminaire still hides them. Bulbs you hid yourself are left alone.

## Entities

| Entity | Meaning |
|---|---|
| `light.<name>` | The luminaire. Attributes: `members`, `desynced` |
| `binary_sensor.<name>_bulbs_out_of_sync` | On when a bulb did not follow after the retries. Attribute: `members` |

## Actions

`luminaire.resync`: send the luminaire's state to every bulb again.

```yaml
action: luminaire.resync
target:
  entity_id: light.kitchen_pendant
```

## Events

```yaml
# luminaire_member_desynced
luminaire: light.kitchen_pendant
member: light.kitchen_pendant_left
expected: {state: "on", brightness: 200}
actual: {state: "off"}
retries: 2
```

`luminaire_member_resynced` carries `luminaire` and `member`.

## Troubleshooting

- *Diagnostics* (on the luminaire's device page) show the options, each bulb's
  state and capabilities, and the last command sent to each bulb.
- A bulb that is always out of sync with a small brightness gap may round its
  brightness differently: please open an issue with the diagnostics.
