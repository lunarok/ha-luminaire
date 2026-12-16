# Luminaire documentation

*[Version française](../fr/README.md)*

## Create a luminaire

*Settings > Devices & services > Add integration > Luminaire > Create a
luminaire*, then:

| Field | Meaning | Default |
|---|---|---|
| Name | Name of the light, for example "Kitchen pendant". Several luminaires may share a name | |
| Area | Room of the luminaire's device, set once at creation. The entry is listed as "Name (Area)" so that "Spots" in two rooms can be told apart; the light itself stays "Spots" | |
| Bulbs | The lights that make up the luminaire (at least two) | |
| Hide the bulbs | Hide the bulbs so that only the luminaire shows up in dashboards and voice assistants | on |
| Check delay | Time to wait after each command (plus its transition) before checking each bulb | 5 s |
| Retries | How many times a bulb that did not follow is sent the command again | 2 |
| Brightness split | Same level, same flux or automatic, see [Brightness split](#brightness-split) | Automatic |
| Low level: turn some bulbs off | See [Brightness split](#brightness-split) | on |
| Estimate power and energy | See [Power and energy](#power-and-energy) | on |
| Bulb changed from elsewhere | Restore, follow or ignore, see [Reliability](#reliability-check-and-retry) | Restore |
| Unavailable bulbs allowed | See [Reliability](#reliability-check-and-retry) | empty (usable while one bulb is) |
| Colour temperature range | Intersection or union, see [What the luminaire does](#what-the-luminaire-does) | Intersection |
| White bulbs in colour mode | Closest temperature or turn off | Closest temperature |
| Radio group | Zigbee group for fast send, see [Radio group](#radio-group-fast-send) | empty |

All of them, except the name and the area, can be changed later in
*Configure > Luminaire settings*. Per-bulb settings are in *Configure > Bulb
settings*.

Each luminaire is its own entry, so you can add, change (*Configure*) or remove
one without touching the others.

A bulb may belong to several luminaires, but each of them then drives it, and
with "restore" each one puts it back to its own state: a warning shows up in
*Settings > Repairs* until the bulb is in one luminaire only.

## Take over an existing light group

*Settings > Devices & services > Add integration > Luminaire > Take over a light
group*, then pick a light group created from the user interface (Group helper).

The next screen is a **preview**: it lists what will happen, and nothing changes
until you check the confirmation box. Close the window to keep the preview only.

If you confirm, the group helper is deleted and the luminaire takes:

- its bulbs, name, area, icon, labels and aliases;
- its voice assistant settings (exposed or not);
- its **entity id**, so automations, scripts, dashboards, voice assistants and
  other integrations that used the group keep working.

The bulbs are hidden, and the other settings get their default values: change
them in *Configure* afterwards.

Several groups may have the same name in different areas ("Spots" in the
kitchen and in the bathroom): each takeover gives one luminaire, listed as
"Spots (Kitchen)" and "Spots (Bathroom)", and each light keeps the name "Spots".
A group can only be taken over once: picking a group that is already taken over,
or being taken over in another window, shows an error on the group field.

Luminaires created before 0.2.1 keep their title and device name as they are.

This cannot be undone automatically: to go back, delete the luminaire and create
the group again. Groups defined in YAML are refused: remove them from your
configuration and create the luminaire instead.

## What the luminaire does

- **One command per bulb, sent in parallel**: every bulb gets its own command,
  shaped to what it can do. With a [radio group](#radio-group-fast-send), a
  command that is the same for every bulb is sent once to the group instead,
  and each bulb is still checked.
- **Brightness split** between bulbs: same level, or same flux for bulbs of
  different power (see below).
- **Colour temperature range** (*Colour temperature range* setting):
  - *Intersection* (default): the range that *every* bulb can reach, so the
    luminaire always looks even;
  - *Union*: the widest range. At the ends, a colour bulb whose white range
    stops short gets the matching colour (`xy`), and a white-only bulb stays at
    its limit.

  - *Union, white only*: the widest range, but no bulb is ever switched to a
    colour; each one stays at its own limit.

  A temperature is also clamped to each bulb's own range before it is sent. If
  the ranges do not overlap at all, the union is used.

  Two brands seldom give the same tint for the same colour: at 2200 K reached
  with `xy`, one may look pink and another yellow. The colour mode cannot make
  the warm white of different brands even; prefer *Union, white only* or set
  the bulbs' real range and offsets.
- **Colour**: sent to colour bulbs. White-only bulbs get the closest
  temperature, or are turned off (*White bulbs in colour mode* setting).
- **The luminaire reports what was asked**, not an average of the bulbs, and
  does not flip while a bulb is being corrected. This keeps automatic lighting
  integrations happy.

## Brightness split

*Configure > Luminaire settings > Brightness split*:

- **Same level**: every bulb gets the same percentage.
- **Same flux**: every bulb gives the same amount of light (lumens). With bulbs
  of different power, the stronger ones are pushed less, so the luminaire looks
  even. When a bulb cannot give its share (at high brightness), it is at 100 %
  and the others make up for it. It needs every bulb's light output (see
  below); otherwise the luminaire falls back to the same level.
- **Automatic** (default): same flux when the light outputs are known and
  differ, same level otherwise.

The light attribute `distribution` shows the split actually used, and
`member_levels` the level sent to each bulb (0 = off).

**Low level** (on by default): when the bulbs cannot all stay at or above their
minimum level, the last bulbs of the list are turned off and the first ones give
the light, instead of every bulb flickering at a level it cannot hold. Order the
bulbs so that the one to keep (for example the middle one) comes first.

## Bulb settings

*Configure > Bulb settings*, then pick a bulb:

| Setting | Meaning | Default |
|---|---|---|
| Light output (lm) | Light at full brightness, on the box or the bulb | |
| Power (W) | Used when the light output is unknown, counted as 100 lm per watt (LED) | |
| Minimum level (%) | Below this level the bulb does not light reliably | 1 |
| Dimming curve | 1 for a linear bulb; above 1 if it looks too bright at low levels compared with the others, below 1 if too dim | 1.0 |
| Temperature offset (K) | Added to the colour temperature sent to this bulb, to match brands visually (e.g. -200 K if it looks cooler) | 0 |
| Turn on without transition | For controllers (LED strips) that stay dark when turned on from off with a transition | off |
| Standby power (W) | Drawn when the bulb is off but powered, for the energy estimate | 0.5 |
| Start level (%) | Turned on from off towards a lower level, the bulb first starts at this level without transition, then goes down | empty |
| Real minimum / maximum temperature (K) | The range the bulb really reaches, when it differs from what it announces. Used for the luminaire's range and to clamp what is sent | empty (announced) |
| Warm offset / cool offset (K) | Two-point temperature correction, at 2700 K and at 5000 K, linear in between, the nearest one beyond. Each one left empty uses the temperature offset | empty |
| Check delay (s) | This bulb's own check delay, for slow bulbs or weak radio links | empty (luminaire's) |

To find a bulb's light output, look for "lm" on the box or the bulb, or in the
model's page on the manufacturer's site.

**Real range.** Some bulbs announce a wider range than they reach: sent
2200 K, they answer 2702 K. Set their real minimum, and the luminaire's range
(intersection) stays even. Diagnostics list the bulbs that answered with a
temperature far from the one sent (`kelvin_mismatches`), a sign that their real
range is narrower.

**Matching brands by eye.** Put the bulbs side by side. In the evening, set the
luminaire to 2700 K and adjust the *warm offset* of the bulb that looks
different; during the day, do the same at 5000 K with the *cool offset*. For
example -700 K warm and -200 K cool for a bulb whose warm white looks cooler
than the others.

## Reliability: check and retry

After each command, the luminaire waits for the check delay (plus the
transition), then compares each bulb with what it was sent: on or off, and
brightness within 5 steps out of 255. A bulb that did not follow is sent the
command again, up to the number of retries.

- **Slow bulbs**: each bulb's answer time is learned (median of its last 20
  answers, plus half). When a bulb usually answers later than the check delay,
  the luminaire waits for it, up to 60 s. A bulb can also get its own check
  delay in its settings. Diagnostics show each bulb's `response_times` and the
  `check_delays` used.
- A bulb is only reported out of sync after the last retry **and** a grace
  period, so a late answer does not raise a passing alarm.

- **Late commands**: a bulb that changes state against the last command shortly
  after it (for example a turn on that arrives after the turn off) is corrected.
- **Unavailable bulbs**: the luminaire stays usable with the others, unless more
  bulbs than *Unavailable bulbs allowed* are unavailable. A bulb that comes back
  gets the luminaire's state. The *Available bulbs* sensor counts them.
- **Bulb changed from elsewhere** (a remote bound to the bulb, its own app, a
  glitch), outside the check:
  - *Restore the luminaire's state* (default): the bulb is put back, up to the
    number of retries;
  - *Follow the change*: the whole luminaire takes it (on/off, and brightness in
    same level mode);
  - *Ignore*: the bulb is left as it is.

  If a wall switch or remote acts on a single bulb on purpose, choose *Follow*
  or *Ignore*.
- A bulb still off target after the retries is **out of sync**: it is listed in
  the luminaire's `desynced` attribute, the *Bulbs out of sync* sensor turns on,
  a `luminaire_member_desynced` event is fired and a repair is raised in
  *Settings > Repairs*. When it follows again, a
  `luminaire_member_resynced` event is fired and the repair goes away.

## Radio group: fast send

Sending a command bulb by bulb makes a "popcorn" effect on large luminaires. If
your Zigbee network has a group holding exactly the luminaire's bulbs (a ZHA
group or a Zigbee2MQTT group, shown as a light), pick it in *Radio group*:

- when every bulb gets the same command (same level, same colour, no start
  level), it is sent **once** to the group and all bulbs change together;
- each bulb is then **checked** as usual, and those that missed the group
  command are sent it one by one;
- when the bulbs need different commands (split by flux, temperature
  correction, white bulbs in colour mode, start level), they are sent one by one.

The group must hold the same bulbs as the luminaire. When the group lists its
lights (`entity_id` attribute), this is checked. Diagnostics show how the last
command was sent (`last_send`: `group` or `unicast`).

Some bulbs do not report their state after a group command. The check then
finds them off target and sends them the command again on their own: it works,
but no faster than without a group. Configure reporting on those bulbs if you
can.

## Power and energy

With *Estimate power and energy* (on by default), the luminaire gets a power
sensor (W) and an energy sensor (kWh). For each bulb: standby power when off,
and when on, standby plus the rated power above it in proportion to the
brightness reported by the bulb; nothing when unavailable (power cut). The rated
power is the bulb's *Power* setting, or its light output at 100 lm per watt.
Bulbs with neither are listed in `bulbs_without_power` and count as 0.

Turning the estimate off removes both sensors and their history; turning it
back on creates them again.

To replace a Powercalc sensor without losing history, keep both for a while,
then remove the Powercalc one, or give the luminaire's sensor its entity id.

## Hidden bulbs

With *Hide the bulbs*, the bulbs are hidden (by the integration) and kept hidden
if something shows them again, for example editing them elsewhere. They are
shown again when the luminaire is deleted or the option is turned off, unless
another luminaire still hides them. Bulbs you hid yourself are left alone.

## Entities

| Entity | Meaning |
|---|---|
| `light.<name>` | The luminaire. Attributes: `members`, `member_levels`, `distribution`, `desynced` |
| `sensor.<name>_available_bulbs` | Number of available bulbs. Attributes: `total`, `unavailable` |
| `sensor.<name>_power` | Estimated power (W). Attribute: `bulbs_without_power` |
| `sensor.<name>_energy` | Estimated energy (kWh), for the Energy dashboard |
| `binary_sensor.<name>_bulbs_out_of_sync` | On when a bulb did not follow after the retries. Attribute: `members` |

## Actions

`luminaire.resync`: send the luminaire's state to every bulb again.

```yaml
action: luminaire.resync
target:
  entity_id: light.kitchen_pendant
```

`luminaire.set_member_level`: set one bulb to its own level (0 turns it off),
until the next command of the luminaire. The bulb is still checked and is not
"restored" meanwhile. Works while the luminaire is off, for example to keep a
single bulb on as a night light.

```yaml
action: luminaire.set_member_level
target:
  entity_id: light.kitchen_pendant
data:
  member: light.kitchen_pendant_left
  brightness_pct: 20
```

`luminaire.identify`: blink one bulb three times, then give it its state back,
to find which bulb is which.

```yaml
action: luminaire.identify
target:
  entity_id: light.kitchen_pendant
data:
  member: light.kitchen_pendant_left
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
- A bulb set apart with `luminaire.set_member_level` goes back to the
  luminaire's state at the next command of the luminaire.
- Not sure which bulb is which? Use `luminaire.identify` on it.
- With a radio group, `last_send` stays `unicast` when the bulbs need different
  commands (split by flux, temperature correction, start level): this is
  expected.
