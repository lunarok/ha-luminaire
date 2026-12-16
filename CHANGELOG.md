# Changelog

All notable changes, in English and French. This file is updated by the
release workflow from the notes of each merged pull request.

Toutes les évolutions notables, en anglais et en français. Ce fichier est mis
à jour par le workflow de release à partir des notes de chaque PR fusionnée.

<!-- releases -->

## 0.0.3 - 2026-12-16

### English

#### New

- Brightness split between bulbs: same level, same flux (each bulb gives the same light, for bulbs of different power) or automatic.
- Low level mode: when the bulbs cannot all stay above their minimum level, the last bulbs of the list are turned off instead of flickering.
- Per-bulb settings (Configure > Bulb settings): light output or power, minimum level, dimming curve.
- Light attributes show the split used and the level sent to each bulb.
- The options are now a menu: Luminaire settings, Bulb settings. Existing settings are kept.

### Français

#### Nouveautés

- Répartition de la luminosité entre les ampoules : même niveau, même flux (chaque ampoule donne la même lumière, pour des ampoules de puissances différentes) ou automatique.
- Mode bas niveau : quand les ampoules ne peuvent pas toutes rester au-dessus de leur niveau minimum, les dernières de la liste sont éteintes au lieu de scintiller.
- Réglages par ampoule (Configurer > Réglages d'une ampoule) : flux ou puissance, niveau minimum, courbe de gradation.
- Les attributs de la lumière indiquent la répartition utilisée et le niveau envoyé à chaque ampoule.
- Les options sont désormais un menu : Réglages du luminaire, Réglages d'une ampoule. Les réglages existants sont conservés.


## 0.0.2 - 2026-12-16

### English

#### New

- Luminaire light: one command per bulb sent in parallel, same level for every bulb, colour temperature range shared by all bulbs, colour sent to colour bulbs only.
- Checks after each command and retries bulbs that did not follow; bulbs still off target are reported (attribute, "Bulbs out of sync" sensor, events).
- Late states that contradict the last command are corrected; a bulb that comes back gets the luminaire's state.
- Member bulbs are hidden and kept hidden.
- Options (bulbs, hiding, check delay, retries), `luminaire.resync` action, diagnostics.

#### Fixes

- Release notes no longer include text after a horizontal rule.

### Français

#### Nouveautés

- Lumière du luminaire : un ordre par ampoule envoyé en parallèle, même niveau pour toutes les ampoules, plage de températures commune à toutes, couleur envoyée aux seules ampoules couleur.
- Vérification après chaque ordre et relance des ampoules qui ne l'ont pas suivi ; celles encore en écart sont signalées (attribut, capteur « Ampoules désynchronisées », événements).
- Les états en retard qui contredisent le dernier ordre sont corrigés ; une ampoule qui revient reçoit l'état du luminaire.
- Les ampoules membres sont masquées, et le restent.
- Options (ampoules, masquage, délai de vérification, relances), action `luminaire.resync`, diagnostics.

#### Corrections

- Les notes de version n'incluent plus le texte situé après une ligne horizontale.


## 0.0.1 - 2026-12-16

### English

#### New

- Repository skeleton: create a luminaire from the UI (name and bulbs). The light itself arrives in 0.1.
- CI on every pull request and automatic releases with bilingual notes.

### Français

#### Nouveautés

- Squelette du dépôt : création d'un luminaire depuis l'interface (nom et ampoules). La lumière elle-même arrive en 0.1.
- CI sur chaque pull request et releases automatiques avec notes bilingues.
