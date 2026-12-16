# Luminaire

*[Read in English](README.md)*

Une intégration Home Assistant qui fait de plusieurs ampoules une seule
lumière fiable, un **luminaire** :

- elle tient compte de ce que sait faire chaque ampoule (flux lumineux, plage
  de températures de couleur, couleur ou non, niveau minimum, comportement à
  l'allumage) ;
- elle envoie l'ordre à chaque ampoule et **vérifie que chacune l'a suivi**,
  en relançant celles qui ne l'ont pas fait.

> **État : 1.0.** Stable : les options et entités de cette version sont
> conservées dans les versions 1.x suivantes, ou migrées automatiquement.

## Fonctionnalités

- Lumière du luminaire : un ordre par ampoule envoyé en parallèle, ou une seule
  fois par un groupe radio (Zigbee) quand il est identique pour toutes, puis
  vérification et relance de chaque ampoule.
- Répartition de la luminosité : même niveau, même flux pour des ampoules de
  puissances différentes, mode bas niveau.
- Réglages par ampoule : flux ou puissance, niveau minimum, courbe de
  gradation, correction de température (en un ou deux points), plage de
  températures réelle, allumage sans transition, niveau de démarrage,
  puissance en veille, délai de vérification.
- Plage de températures : intersection, union, ou union en blanc seulement ;
  ampoules blanches en mode couleur.
- Délai de vérification appris du temps de réponse de chaque ampoule.
- Ampoules modifiées ailleurs : remettre, suivre ou ignorer ; ampoules
  indisponibles.
- Réparations pour les ampoules qui restent désynchronisées, événements,
  diagnostics.
- Estimation de la puissance et de l'énergie.
- Ampoules membres masquées ; reprise d'un groupe de lumières existant avec
  simulation ; plusieurs luminaires du même nom dans des pièces différentes.
- Actions : `resync`, `set_member_level`, `identify`.
- Anglais et français.

## Feuille de route

À venir : réglages proposés d'après le modèle d'ampoule ; carte de diagnostic.

## Installation

Par HACS, en dépôt personnalisé (`lunarok/ha-luminaire`, catégorie
*Intégration*), puis *Paramètres > Appareils et services > Ajouter une
intégration > Luminaire*.

## Documentation

Voir [docs/fr](docs/fr/README.md).

## Licence

GPL-3.0
