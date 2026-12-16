# Documentation de Luminaire

*[English version](../en/README.md)*

## Créer un luminaire

*Paramètres > Appareils et services > Ajouter une intégration > Luminaire*,
puis :

| Champ | Sens | Défaut |
|---|---|---|
| Nom | Nom de la lumière, par exemple « Suspension cuisine » | |
| Ampoules | Les lumières qui composent le luminaire (au moins deux) | |
| Masquer les ampoules | Masque les ampoules pour que seul le luminaire apparaisse dans les tableaux de bord et les assistants vocaux | oui |
| Délai de vérification | Attente après chaque ordre (plus sa transition) avant de vérifier chaque ampoule | 5 s |
| Relances | Nombre de renvois de l'ordre à une ampoule qui ne l'a pas suivi | 2 |

Chaque luminaire est une entrée à part : on peut en ajouter, en modifier
(*Configurer*) ou en supprimer un sans toucher aux autres.

## Ce que fait le luminaire

- **Un ordre par ampoule, envoyés en parallèle**, plutôt qu'un seul message à un
  groupe radio : chaque ampoule reçoit son propre ordre.
- **Même niveau pour toutes les ampoules** (la répartition par flux et les
  courbes par ampoule arrivent dans une version suivante).
- **Plage de températures** : le luminaire annonce la plage que *toutes* les
  ampoules savent atteindre (l'intersection), pour un rendu toujours homogène.
  La température est aussi ramenée dans la plage de chaque ampoule avant
  l'envoi. Si les plages ne se recouvrent pas du tout, c'est l'union qui est
  utilisée.
- **Couleur** : envoyée aux seules ampoules couleur ; les ampoules blanches
  gardent leur température.
- **Le luminaire renvoie l'état demandé**, pas une moyenne des ampoules, et ne
  bascule pas pendant qu'il corrige une ampoule. Les intégrations d'éclairage
  automatique le pilotent donc comme une lumière normale.

## Fiabilité : vérifier et relancer

Après chaque ordre, le luminaire attend le délai de vérification (plus la
transition), puis compare chaque ampoule à ce qui lui a été envoyé : marche ou
arrêt, et luminosité à 5 pas près sur 255. Une ampoule qui n'a pas suivi reçoit
de nouveau l'ordre, autant de fois que le nombre de relances.

- **Ordres en retard** : une ampoule qui change d'état à l'encontre du dernier
  ordre peu après celui-ci (par exemple un allumage reçu après l'extinction) est
  corrigée.
- **Ampoules indisponibles** : le luminaire reste utilisable avec les autres.
  Une ampoule qui revient reçoit l'état du luminaire.
- Une ampoule toujours en écart après les relances est **désynchronisée** : elle
  figure dans l'attribut `desynced` du luminaire, le capteur *Ampoules
  désynchronisées* passe à « Problème » et un événement
  `luminaire_member_desynced` est émis. Quand elle suit de nouveau, un
  événement `luminaire_member_resynced` est émis.

## Ampoules masquées

Avec *Masquer les ampoules*, les ampoules sont masquées (par l'intégration) et
le restent si quelque chose les réaffiche. Elles sont réaffichées à la
suppression du luminaire ou si l'option est désactivée, sauf si un autre
luminaire les masque encore. Les ampoules que vous avez masquées vous-même ne
sont pas touchées.

## Entités

| Entité | Sens |
|---|---|
| `light.<nom>` | Le luminaire. Attributs : `members`, `desynced` |
| `binary_sensor.<nom>_ampoules_desynchronisees` | « Problème » quand une ampoule n'a pas suivi après les relances. Attribut : `members` |

## Actions

`luminaire.resync` : renvoyer l'état du luminaire à toutes ses ampoules.

```yaml
action: luminaire.resync
target:
  entity_id: light.suspension_cuisine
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
