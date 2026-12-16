# Changelog

All notable changes, in English and French. This file is updated by the
release workflow from the notes of each merged pull request.

Toutes les évolutions notables, en anglais et en français. Ce fichier est mis
à jour par le workflow de release à partir des notes de chaque PR fusionnée.

<!-- releases -->

## 1.1.0 - 2026-12-16

### English

#### New

- **Slow bulbs**: the luminaire learns each bulb's answer time (median of its last 20 answers) and waits for it before checking, up to 60 s. Optional per-bulb check delay. Diagnostics show `response_times` and `check_delays`.
- **Real temperature range** per bulb (real minimum and maximum), for bulbs that announce a wider range than they reach. Used for the luminaire's range and to clamp what is sent. Diagnostics list bulbs that answered with a temperature far from the one sent (`kelvin_mismatches`).
- **Two-point temperature correction** per bulb: warm offset (2700 K) and cool offset (5000 K), linear in between. The existing single offset still applies when they are empty.
- New colour temperature range **Union, white only**: the widest range, but no bulb is switched to a colour to reach a temperature.
- Documentation: how to match brands by eye, and why the colour mode cannot make the warm white of different brands even.

#### Fixes

- A bulb is only reported out of sync after the last retry and a grace period, so a late answer no longer raises a passing alarm.

#### Breaking changes

- None: existing settings keep their meaning.

### Français

#### Nouveautés

- **Ampoules lentes** : le luminaire apprend le temps de réponse de chaque ampoule (médiane de ses 20 dernières réponses) et l'attend avant de vérifier, jusqu'à 60 s. Délai de vérification facultatif par ampoule. Les diagnostics indiquent `response_times` et `check_delays`.
- **Plage de températures réelle** par ampoule (minimum et maximum réels), pour les ampoules qui annoncent une plage plus large que celle qu'elles atteignent. Utilisée pour la plage du luminaire et pour borner ce qui est envoyé. Les diagnostics listent les ampoules qui ont répondu avec une température éloignée de celle envoyée (`kelvin_mismatches`).
- **Correction de température en deux points** par ampoule : au chaud (2700 K) et au froid (5000 K), linéaire entre les deux. La correction unique existante s'applique quand elles sont vides.
- Nouvelle plage de températures **Union, blanc seulement** : la plage la plus large, sans jamais passer une ampoule en couleur pour atteindre une température.
- Documentation : comment accorder des marques à l'œil, et pourquoi le mode couleur ne peut pas homogénéiser le blanc chaud de marques différentes.

#### Corrections

- Une ampoule n'est déclarée désynchronisée qu'après la dernière relance et un délai de grâce : une réponse tardive ne déclenche plus d'alerte passagère.

#### Changements cassants

- Aucun : les réglages existants gardent leur sens.


## 1.0.1 - 2026-12-16

### English

#### Fixes

- Bulb settings form: every saved value is shown again, including "Turn on without transition" and "Standby power". Saving the form without changes no longer resets them.
- Turning "Estimate power and energy" off now removes the power and energy sensors from the registry, instead of leaving them unavailable.

### Français

#### Corrections

- Formulaire des réglages d'une ampoule : toutes les valeurs enregistrées s'affichent de nouveau, y compris « Allumer sans transition » et « Puissance en veille ». Valider le formulaire sans rien changer ne les remet plus à zéro.
- Désactiver « Estimer la puissance et l'énergie » supprime désormais les capteurs de puissance et d'énergie du registre, au lieu de les laisser indisponibles.


## 1.0.0 - 2026-12-16

### English

#### New

- **Version 1.0**: stable. Options and entities of this version are kept in later 1.x versions, or migrated automatically.
- Documentation: every luminaire setting is listed with its default in the creation table; troubleshooting tips for `set_member_level`, `identify` and the radio group.
- README: list of features.

#### Fixes

- Documentation: the description of sending no longer contradicts the radio group option.
- Changelog: empty placeholder sections removed; release notes now drop a "- -" placeholder.

#### Breaking changes

- None.

### Français

#### Nouveautés

- **Version 1.0** : stable. Les options et entités de cette version sont conservées dans les versions 1.x suivantes, ou migrées automatiquement.
- Documentation : tous les réglages du luminaire sont listés avec leur valeur par défaut dans le tableau de création ; conseils de dépannage pour `set_member_level`, `identify` et le groupe radio.
- README : liste des fonctionnalités.

#### Corrections

- Documentation : la description de l'envoi ne contredit plus l'option groupe radio.
- Changelog : sections vides retirées ; les notes de version ignorent désormais un « - - » laissé vide.

#### Changements cassants

- Aucun.


## 0.3.0 - 2026-12-16

### English

#### New

- **Radio group** option: when every bulb gets the same command, it is sent once to a Zigbee group (ZHA or Zigbee2MQTT) so all bulbs change together, then each bulb is checked and those that missed it are sent the command one by one. Bulbs that need different commands are still sent one by one.
- `luminaire.set_member_level` action: set one bulb to its own level (0 turns it off) until the next command of the luminaire, even while the luminaire is off.
- `luminaire.identify` action: blink one bulb three times, then give it its state back.
- Diagnostics show how the last command was sent (`last_send`).

#### Breaking changes

- None.

### Français

#### Nouveautés

- Option **Groupe radio** : quand toutes les ampoules reçoivent le même ordre, il est envoyé une seule fois à un groupe Zigbee (ZHA ou Zigbee2MQTT) et elles changent toutes ensemble ; chaque ampoule est ensuite vérifiée, et celles qui l'ont manqué reçoivent l'ordre une par une. Les ampoules qui ont besoin d'ordres différents restent commandées une par une.
- Action `luminaire.set_member_level` : régler une ampoule à son propre niveau (0 l'éteint) jusqu'au prochain ordre du luminaire, même luminaire éteint.
- Action `luminaire.identify` : faire clignoter trois fois une ampoule, puis lui rendre son état.
- Les diagnostics indiquent comment le dernier ordre a été envoyé (`last_send`).

#### Changements cassants

- Aucun.


## 0.2.1 - 2026-12-16

### English

#### New

- Create a luminaire with an optional **area**: its device is placed there, and the entry is listed as "Name (Area)".
- Warning in *Repairs* when a bulb belongs to several luminaires (each of them drives it, and "restore" makes them fight).

#### Fixes

- Several luminaires can share a name ("Spots" in the kitchen and in the bathroom), when created or when taking over a group. The light keeps the bare name; the area tells them apart.
- A group can be taken over only once, checked on its identity rather than its name. A conflict (already taken over, or being taken over in another window) shows as an error on the group field, before the preview.
- If the group disappears during the preview, the flow asks for another group instead of failing.

#### Breaking changes

- None. Luminaires created before this version keep their title and device name unchanged.

### Français

#### Nouveautés

- Création d'un luminaire avec une **pièce** facultative : son appareil y est placé et l'entrée s'affiche « Nom (Pièce) ».
- Avertissement dans *Réparations* quand une ampoule appartient à plusieurs luminaires (chacun la commande, et « remettre » les fait se contredire).

#### Corrections

- Plusieurs luminaires peuvent porter le même nom (« Spots » dans la cuisine et dans la salle de bain), à la création comme à la reprise d'un groupe. La lumière garde le nom seul ; la pièce les distingue.
- Un groupe ne peut être repris qu'une fois, contrôlé sur son identité et non sur son nom. Un conflit (déjà repris, ou en cours de reprise dans une autre fenêtre) s'affiche en erreur sur le champ du groupe, avant la simulation.
- Si le groupe disparaît pendant la simulation, l'assistant demande un autre groupe au lieu d'échouer.

#### Changements cassants

- Aucun. Les luminaires créés avant cette version gardent leur titre et leur nom d'appareil.


## 0.2.0 - 2026-12-16

### English

#### New

- Colour temperature range: intersection (always even, default) or union (widest; colour bulbs reach the ends with a matching colour).
- White-only bulbs in colour mode get the closest temperature, or can be turned off.
- Version 0.2: per-bulb turn-on settings and temperature offset, power and energy estimates, bulbs changed from elsewhere, available bulbs, temperature range union.

### Français

#### Nouveautés

- Plage de températures : intersection (rendu toujours homogène, défaut) ou union (la plus large ; les ampoules couleur atteignent les extrémités avec une couleur équivalente).
- En mode couleur, les ampoules blanches seules reçoivent la température la plus proche, ou peuvent être éteintes.
- Version 0.2 : réglages d'allumage et correction de température par ampoule, puissance et énergie estimées, ampoules modifiées ailleurs, ampoules disponibles, union des plages de température.


## 0.1.3 - 2026-12-16

### English

#### New

- Bulb changed from elsewhere: restore the luminaire's state (default), follow the change for the whole luminaire, or ignore it.
- Available bulbs sensor.
- Optional number of unavailable bulbs allowed before the luminaire becomes unavailable.

#### Breaking changes

- A bulb changed from elsewhere is now put back in the luminaire's state by default. Choose "Follow" or "Ignore" in the luminaire settings if a remote or switch acts on one bulb on purpose.

### Français

#### Nouveautés

- Ampoule modifiée ailleurs : remettre l'état du luminaire (défaut), faire suivre le changement par tout le luminaire, ou l'ignorer.
- Capteur « Ampoules disponibles ».
- Nombre optionnel d'ampoules indisponibles tolérées avant que le luminaire devienne indisponible.

#### Changements cassants

- Une ampoule modifiée ailleurs est désormais remise dans l'état du luminaire par défaut. Choisissez « Suivre » ou « Ignorer » dans les réglages du luminaire si une télécommande ou un interrupteur agit volontairement sur une seule ampoule.


## 0.1.2 - 2026-12-16

### English

#### New

- Power (W) and energy (kWh) sensors per luminaire, estimated from each bulb's level, rated power and standby power. Can be turned off in the luminaire settings.
- Per-bulb standby power setting.

### Français

#### Nouveautés

- Capteurs de puissance (W) et d'énergie (kWh) par luminaire, estimés à partir du niveau, de la puissance nominale et de la puissance en veille de chaque ampoule. Désactivables dans les réglages du luminaire.
- Réglage de la puissance en veille par ampoule.


## 0.1.1 - 2026-12-16

### English

#### New

- Per-bulb temperature offset, to match bulbs of different brands visually.
- Per-bulb "turn on without transition", for controllers that stay dark when turned on with a transition.
- Per-bulb start level: a bulb turned on towards a low level first starts at this level, then goes down.

### Français

#### Nouveautés

- Correction de température par ampoule, pour accorder visuellement des marques différentes.
- « Allumer sans transition » par ampoule, pour les contrôleurs qui restent noirs quand on les allume avec une transition.
- Niveau de démarrage par ampoule : une ampoule allumée vers un niveau bas démarre d'abord à ce niveau, puis descend.


## 0.1.0 - 2026-12-16

### English

#### New

- Repairs: a bulb that stays out of sync after the retries shows up in Settings > Repairs, until it follows again.
- Luminaire icon and logo, in light and dark versions (Home Assistant 2026.3 or later).
- First 0.1 release: luminaire light with checks and retries, brightness split by light output, per-bulb settings, hidden bulbs, takeover of existing light groups with a preview, diagnostics, English and French.

### Français

#### Nouveautés

- Réparations : une ampoule qui reste désynchronisée après les relances apparaît dans Paramètres > Réparations, jusqu'à ce qu'elle suive de nouveau.
- Icône et logo du luminaire, en versions claire et sombre (Home Assistant 2026.3 ou plus récent).
- Première version 0.1 : lumière du luminaire avec vérification et relances, répartition par flux, réglages par ampoule, ampoules masquées, reprise des groupes existants avec simulation, diagnostics, anglais et français.


## 0.0.4 - 2026-12-16

### English

#### New

- Take over an existing light group: the luminaire takes the group's bulbs, name, area, icon, labels, aliases, voice assistant settings and entity id, so whatever used the group keeps working.
- A preview lists what will change before anything happens; nothing changes until you confirm.

### Français

#### Nouveautés

- Reprise d'un groupe de lumières existant : le luminaire reprend les ampoules, le nom, la zone, l'icône, les étiquettes, les alias, les réglages d'assistants vocaux et l'entity id du groupe, pour que tout ce qui utilisait le groupe continue de fonctionner.
- Une simulation liste ce qui va changer avant toute action ; rien ne change tant que vous ne confirmez pas.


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
