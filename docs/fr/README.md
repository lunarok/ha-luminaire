# Documentation de Luminaire

*[English version](../en/README.md)*

## Créer un luminaire

*Paramètres > Appareils et services > Ajouter une intégration > Luminaire >
Créer un luminaire*, puis :

| Champ | Sens | Défaut |
|---|---|---|
| Nom | Nom de la lumière, par exemple « Suspension cuisine ». Plusieurs luminaires peuvent porter le même nom | |
| Pièce | Pièce de l'appareil du luminaire, fixée une fois à la création. L'entrée s'affiche « Nom (Pièce) » pour distinguer « Spots » dans deux pièces ; la lumière elle-même reste « Spots » | |
| Ampoules | Les lumières qui composent le luminaire (au moins deux) | |
| Masquer les ampoules | Masque les ampoules pour que seul le luminaire apparaisse dans les tableaux de bord et les assistants vocaux | oui |
| Délai de vérification | Attente après chaque ordre (plus sa transition) avant de vérifier chaque ampoule | 5 s |
| Relances | Nombre de renvois de l'ordre à une ampoule qui ne l'a pas suivi | 2 |
| Répartition de la luminosité | Même niveau, même flux ou automatique, voir [Répartition de la luminosité](#répartition-de-la-luminosité) | Automatique |
| Bas niveau : éteindre une partie des ampoules | Voir [Répartition de la luminosité](#répartition-de-la-luminosité) | oui |
| Estimer la puissance et l'énergie | Voir [Puissance et énergie](#puissance-et-énergie) | oui |
| Ampoule modifiée ailleurs | Remettre, suivre ou ignorer, voir [Fiabilité](#fiabilité--vérifier-et-relancer) | Remettre |
| Ampoules indisponibles tolérées | Voir [Fiabilité](#fiabilité--vérifier-et-relancer) | vide (utilisable tant qu'une ampoule l'est) |
| Plage de températures | Intersection ou union, voir [Ce que fait le luminaire](#ce-que-fait-le-luminaire) | Intersection |
| Ampoules blanches en mode couleur | Température la plus proche ou éteindre | Température la plus proche |
| Groupe radio | Groupe Zigbee pour l'envoi rapide, voir [Groupe radio](#groupe-radio--envoi-rapide) | vide |

Tous, sauf le nom et la pièce, se modifient ensuite dans *Configurer >
Réglages du luminaire*. Les réglages propres à chaque ampoule sont dans
*Configurer > Réglages d'une ampoule*.

Chaque luminaire est une entrée à part : on peut en ajouter, en modifier
(*Configurer*) ou en supprimer un sans toucher aux autres.

Une ampoule peut appartenir à plusieurs luminaires, mais chacun la commande
alors, et avec « remettre » chacun la remet dans son propre état : un
avertissement apparaît dans *Paramètres > Réparations* tant que l'ampoule n'est
pas dans un seul luminaire.

## Reprendre un groupe existant

*Paramètres > Appareils et services > Ajouter une intégration > Luminaire >
Reprendre un groupe de lumières*, puis choisissez un groupe de lumières créé
depuis l'interface (assistant Groupe).

L'écran suivant est une **simulation** : il liste ce qui va se passer, et rien
ne change tant que vous ne cochez pas la case de confirmation. Fermez la fenêtre
pour vous en tenir à la simulation.

Si vous confirmez, l'assistant Groupe est supprimé et le luminaire reprend :

- ses ampoules, son nom, sa zone, son icône, ses étiquettes et ses alias ;
- ses réglages d'assistants vocaux (exposé ou non) ;
- son **entity id**, pour que les automatisations, scripts, tableaux de bord,
  assistants vocaux et autres intégrations qui utilisaient le groupe
  continuent de fonctionner.

Les ampoules sont masquées, et les autres réglages prennent leur valeur par
défaut : modifiez-les ensuite dans *Configurer*.

Plusieurs groupes peuvent porter le même nom dans des pièces différentes
(« Spots » dans la cuisine et dans la salle de bain) : chaque reprise donne un
luminaire, affiché « Spots (Cuisine) » et « Spots (Salle de bain) », et chaque
lumière garde le nom « Spots ». Un groupe ne peut être repris qu'une fois :
choisir un groupe déjà repris, ou en cours de reprise dans une autre fenêtre,
affiche une erreur sur le champ du groupe.

Les luminaires créés avant la 0.2.1 gardent leur titre et leur nom d'appareil
tels quels.

Ce n'est pas annulable automatiquement : pour revenir en arrière, supprimez le
luminaire et recréez le groupe. Les groupes définis en YAML sont refusés :
retirez-les de votre configuration et créez plutôt le luminaire.

## Ce que fait le luminaire

- **Un ordre par ampoule, envoyés en parallèle** : chaque ampoule reçoit son
  propre ordre, adapté à ce qu'elle sait faire. Avec un
  [groupe radio](#groupe-radio--envoi-rapide), un ordre identique pour toutes
  les ampoules est envoyé une seule fois au groupe, et chaque ampoule reste
  vérifiée.
- **Répartition de la luminosité** entre les ampoules : même niveau, ou même
  flux pour des ampoules de puissances différentes (voir plus bas).
- **Plage de températures** (réglage *Plage de températures*) :
  - *Intersection* (défaut) : la plage que *toutes* les ampoules savent
    atteindre, pour un rendu toujours homogène ;
  - *Union* : la plage la plus large. Aux extrémités, une ampoule couleur dont la
    plage de blancs s'arrête avant reçoit la couleur équivalente (`xy`), et une
    ampoule blanche seule reste à sa limite.

  - *Union, blanc seulement* : la plage la plus large, mais aucune ampoule ne
    passe en couleur ; chacune reste à sa propre limite.

  La température est aussi ramenée dans la plage de chaque ampoule avant
  l'envoi. Si les plages ne se recouvrent pas du tout, c'est l'union qui est
  utilisée.

  Deux marques donnent rarement la même teinte pour la même couleur : à 2200 K
  obtenus en `xy`, l'une peut tirer vers le rose et l'autre vers le jaune. Le
  mode couleur ne peut donc pas homogénéiser le blanc chaud de marques
  différentes ; préférez *Union, blanc seulement*, ou réglez la plage réelle et
  les corrections des ampoules.
- **Couleur** : envoyée aux ampoules couleur. Les ampoules blanches seules
  reçoivent la température la plus proche, ou sont éteintes (réglage *Ampoules
  blanches en mode couleur*).
- **Le luminaire renvoie l'état demandé**, pas une moyenne des ampoules, et ne
  bascule pas pendant qu'il corrige une ampoule. Les intégrations d'éclairage
  automatique le pilotent donc comme une lumière normale.

## Répartition de la luminosité

*Configurer > Réglages du luminaire > Répartition de la luminosité* :

- **Même niveau** : chaque ampoule reçoit le même pourcentage.
- **Même flux** : chaque ampoule donne la même quantité de lumière (lumens).
  Avec des ampoules de puissances différentes, les plus fortes sont moins
  poussées et le luminaire reste homogène. Quand une ampoule ne peut pas donner
  sa part (à forte luminosité), elle est à 100 % et les autres compensent. Il
  faut le flux de chaque ampoule (voir plus bas) ; sinon le luminaire revient au
  même niveau.
- **Automatique** (défaut) : même flux quand les flux sont connus et différents,
  même niveau sinon.

L'attribut `distribution` de la lumière indique la répartition utilisée, et
`member_levels` le niveau envoyé à chaque ampoule (0 = éteinte).

**Bas niveau** (actif par défaut) : quand les ampoules ne peuvent pas toutes
rester au-dessus de leur niveau minimum, les dernières de la liste sont éteintes
et les premières éclairent, plutôt que de faire scintiller toutes les ampoules à
un niveau qu'elles ne tiennent pas. Placez en premier l'ampoule à garder (par
exemple celle du milieu).

## Réglages par ampoule

*Configurer > Réglages d'une ampoule*, puis choisir l'ampoule :

| Réglage | Sens | Défaut |
|---|---|---|
| Flux lumineux (lm) | Lumière à pleine luminosité, indiquée sur la boîte ou l'ampoule | |
| Puissance (W) | Utilisée si le flux est inconnu, comptée 100 lm par watt (LED) | |
| Niveau minimum (%) | En dessous, l'ampoule ne s'allume pas de façon fiable | 1 |
| Courbe de gradation | 1 pour une ampoule linéaire ; au-dessus de 1 si elle paraît trop forte à bas niveau par rapport aux autres, en dessous de 1 si trop faible | 1,0 |
| Correction de température (K) | Ajoutée à la température envoyée à cette ampoule, pour accorder visuellement les marques (ex. -200 K si elle paraît plus froide) | 0 |
| Allumer sans transition | Pour les contrôleurs (rubans LED) qui restent noirs quand on les allume avec une transition | non |
| Puissance en veille (W) | Consommée par l'ampoule éteinte mais alimentée, pour l'estimation de consommation | 0,5 |
| Température minimale / maximale réelle (K) | La plage que l'ampoule atteint vraiment, quand elle diffère de celle annoncée. Utilisée pour la plage du luminaire et pour borner ce qui est envoyé | vide (annoncée) |
| Correction au chaud / au froid (K) | Correction de température en deux points, à 2700 K et à 5000 K, linéaire entre les deux, celle du bout le plus proche au-delà. Laissée vide, chacune reprend la correction de température | vide |
| Délai de vérification (s) | Délai propre à cette ampoule, pour les ampoules lentes ou mal reçues | vide (celui du luminaire) |
| Niveau de démarrage (%) | Allumée vers un niveau plus bas, l'ampoule démarre d'abord à ce niveau sans transition, puis descend | vide |

Pour trouver le flux d'une ampoule, cherchez « lm » sur la boîte ou l'ampoule,
ou sur la fiche du modèle chez le fabricant.

**Plage réelle.** Certaines ampoules annoncent une plage plus large que celle
qu'elles atteignent : on leur envoie 2200 K, elles répondent 2702 K. Indiquez
leur minimum réel, et la plage du luminaire (intersection) reste homogène. Les
diagnostics listent les ampoules qui ont répondu avec une température éloignée
de celle envoyée (`kelvin_mismatches`), signe que leur plage réelle est plus
étroite.

**Accorder des marques à l'œil.** Placez les ampoules côte à côte. Le soir,
réglez le luminaire à 2700 K et ajustez la *correction au chaud* de l'ampoule
qui se distingue ; en journée, faites de même à 5000 K avec la *correction au
froid*. Par exemple -700 K au chaud et -200 K au froid pour une ampoule dont le
blanc chaud paraît plus froid que celui des autres.

## Fiabilité : vérifier et relancer

Après chaque ordre, le luminaire attend le délai de vérification (plus la
transition), puis compare chaque ampoule à ce qui lui a été envoyé : marche ou
arrêt, et luminosité à 5 pas près sur 255. Une ampoule qui n'a pas suivi reçoit
de nouveau l'ordre, autant de fois que le nombre de relances.

- **Ampoules lentes** : le temps de réponse de chaque ampoule est appris
  (médiane de ses 20 dernières réponses, plus la moitié). Quand une ampoule
  répond d'habitude après le délai de vérification, le luminaire l'attend,
  jusqu'à 60 s. Une ampoule peut aussi avoir son propre délai dans ses
  réglages. Les diagnostics indiquent les `response_times` de chaque ampoule et
  les `check_delays` utilisés.
- Une ampoule n'est déclarée désynchronisée qu'après la dernière relance **et**
  un délai de grâce : une réponse tardive ne déclenche plus d'alerte passagère.

- **Ordres en retard** : une ampoule qui change d'état à l'encontre du dernier
  ordre peu après celui-ci (par exemple un allumage reçu après l'extinction) est
  corrigée.
- **Ampoules indisponibles** : le luminaire reste utilisable avec les autres,
  sauf si plus d'ampoules que le nombre *Ampoules indisponibles tolérées* sont
  indisponibles. Une ampoule qui revient reçoit l'état du luminaire. Le capteur
  *Ampoules disponibles* les compte.
- **Ampoule modifiée ailleurs** (télécommande liée à l'ampoule, son application,
  un rebond), en dehors de la vérification :
  - *Remettre l'état du luminaire* (défaut) : l'ampoule est remise en place,
    dans la limite du nombre de relances ;
  - *Suivre le changement* : tout le luminaire l'adopte (marche/arrêt, et
    luminosité en mode même niveau) ;
  - *Ignorer* : l'ampoule est laissée ainsi.

  Si un interrupteur ou une télécommande agit volontairement sur une seule
  ampoule, choisissez *Suivre* ou *Ignorer*.
- Une ampoule toujours en écart après les relances est **désynchronisée** : elle
  figure dans l'attribut `desynced` du luminaire, le capteur *Ampoules
  désynchronisées* passe à « Problème » et un événement
  `luminaire_member_desynced` est émis, et une réparation apparaît dans
  *Paramètres > Réparations*. Quand elle suit de nouveau, un
  événement `luminaire_member_resynced` est émis et la réparation disparaît.

## Groupe radio : envoi rapide

Commander les ampoules une par une donne un effet « pop-corn » sur les grands
luminaires. Si votre réseau Zigbee a un groupe qui contient exactement les
ampoules du luminaire (groupe ZHA ou groupe Zigbee2MQTT, vu comme une lumière),
choisissez-le dans *Groupe radio* :

- quand toutes les ampoules reçoivent le même ordre (même niveau, même couleur,
  pas de niveau de démarrage), il est envoyé **une seule fois** au groupe et
  toutes changent ensemble ;
- chaque ampoule est ensuite **vérifiée** comme d'habitude, et celles qui ont
  manqué l'ordre du groupe le reçoivent une par une ;
- quand les ampoules ont besoin d'ordres différents (répartition par flux,
  correction de température, ampoules blanches en mode couleur, niveau de
  démarrage), elles sont commandées une par une.

Le groupe doit contenir les mêmes ampoules que le luminaire. Quand le groupe
liste ses lumières (attribut `entity_id`), c'est vérifié. Les diagnostics
indiquent comment le dernier ordre a été envoyé (`last_send` : `group` ou
`unicast`).

Certaines ampoules ne remontent pas leur état après un ordre de groupe. La
vérification les trouve alors en écart et leur renvoie l'ordre une par une :
ça marche, mais pas plus vite que sans groupe. Configurez le reporting de ces
ampoules si vous le pouvez.

## Puissance et énergie

Avec *Estimer la puissance et l'énergie* (actif par défaut), le luminaire a un
capteur de puissance (W) et un capteur d'énergie (kWh). Pour chaque ampoule :
puissance en veille quand elle est éteinte, et allumée, la veille plus la
puissance nominale au-dessus, proportionnellement à la luminosité indiquée par
l'ampoule ; rien quand elle est indisponible (coupure). La puissance nominale est
le réglage *Puissance* de l'ampoule, ou son flux à 100 lm par watt. Les ampoules
sans l'un ni l'autre figurent dans `bulbs_without_power` et comptent pour 0.

Désactiver l'estimation supprime les deux capteurs et leur historique ; la
réactiver les recrée.

Pour remplacer un capteur Powercalc sans perdre l'historique, gardez les deux
quelque temps, puis supprimez celui de Powercalc, ou donnez son entity id au
capteur du luminaire.

## Ampoules masquées

Avec *Masquer les ampoules*, les ampoules sont masquées (par l'intégration) et
le restent si quelque chose les réaffiche. Elles sont réaffichées à la
suppression du luminaire ou si l'option est désactivée, sauf si un autre
luminaire les masque encore. Les ampoules que vous avez masquées vous-même ne
sont pas touchées.

## Entités

| Entité | Sens |
|---|---|
| `light.<nom>` | Le luminaire. Attributs : `members`, `member_levels`, `distribution`, `desynced` |
| `sensor.<nom>_ampoules_disponibles` | Nombre d'ampoules disponibles. Attributs : `total`, `unavailable` |
| `sensor.<nom>_puissance` | Puissance estimée (W). Attribut : `bulbs_without_power` |
| `sensor.<nom>_energie` | Énergie estimée (kWh), pour le tableau de bord Énergie |
| `binary_sensor.<nom>_ampoules_desynchronisees` | « Problème » quand une ampoule n'a pas suivi après les relances. Attribut : `members` |

## Actions

`luminaire.resync` : renvoyer l'état du luminaire à toutes ses ampoules.

```yaml
action: luminaire.resync
target:
  entity_id: light.suspension_cuisine
```

`luminaire.set_member_level` : régler une ampoule à son propre niveau (0
l'éteint), jusqu'au prochain ordre du luminaire. L'ampoule reste vérifiée et
n'est pas « remise » entre-temps. Fonctionne aussi luminaire éteint, par exemple
pour garder une seule ampoule en veilleuse.

```yaml
action: luminaire.set_member_level
target:
  entity_id: light.suspension_cuisine
data:
  member: light.suspension_cuisine_gauche
  brightness_pct: 20
```

`luminaire.identify` : faire clignoter trois fois une ampoule, puis lui rendre
son état, pour savoir quelle ampoule est laquelle.

```yaml
action: luminaire.identify
target:
  entity_id: light.suspension_cuisine
data:
  member: light.suspension_cuisine_gauche
```

## Événements

```yaml
# luminaire_member_desynced
luminaire: light.suspension_cuisine
member: light.suspension_cuisine_gauche
expected: {state: "on", brightness: 200}
actual: {state: "off"}
retries: 2
```

`luminaire_member_resynced` contient `luminaire` et `member`.

## Dépannage

- Les *diagnostics* (page de l'appareil du luminaire) donnent les options, l'état
  et les capacités de chaque ampoule, et le dernier ordre envoyé à chacune.
- Une ampoule toujours désynchronisée avec un petit écart de luminosité arrondit
  peut-être sa luminosité autrement : ouvrez une issue avec les diagnostics.
- Une ampoule réglée à part avec `luminaire.set_member_level` revient à l'état
  du luminaire au prochain ordre du luminaire.
- Vous ne savez plus quelle ampoule est laquelle ? Utilisez `luminaire.identify`.
- Avec un groupe radio, `last_send` reste à `unicast` quand les ampoules ont
  besoin d'ordres différents (répartition par flux, correction de température,
  niveau de démarrage) : c'est normal.
