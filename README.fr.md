# Luminaire

*[Read in English](README.md)*

Une intégration Home Assistant qui fait de plusieurs ampoules une seule
lumière fiable, un **luminaire** :

- elle tient compte de ce que sait faire chaque ampoule (flux lumineux, plage
  de températures de couleur, couleur ou non, niveau minimum, comportement à
  l'allumage) ;
- elle envoie l'ordre à chaque ampoule et **vérifie que chacune l'a suivi**,
  en relançant celles qui ne l'ont pas fait.

> **État : 0.1.** La lumière du luminaire fonctionne :
> un ordre par ampoule, vérification et relances, répartition par flux pour
> des ampoules de puissances différentes, mode bas niveau, ampoules masquées,
> reprise d'un groupe existant. Testez-la d'abord sur un groupe peu critique.

## Feuille de route

Fait : lumière du luminaire, un ordre par ampoule envoyé en parallèle,
vérification et relances, répartition de la luminosité (même niveau, même flux,
bas niveau), flux, niveau minimum, courbe, correction de température, allumage sans
transition et niveau de démarrage par ampoule, intersection des plages
de température, ampoules membres masquées, reprise d'un groupe existant avec simulation,
réparations pour les ampoules qui restent désynchronisées, puissance et
énergie estimées, ampoules modifiées ailleurs (remettre, suivre ou ignorer),
ampoules disponibles, diagnostics.

À venir : union des plages de température, les ampoules couleur atteignant
les extrémités ;
envoi rapide par groupe radio puis vérification de chaque
ampoule ; actions `set_member_level` et `identify`.

## Installation

Par HACS, en dépôt personnalisé (`lunarok/ha-luminaire`, catégorie
*Intégration*), puis *Paramètres > Appareils et services > Ajouter une
intégration > Luminaire*.

## Documentation

Voir [docs/fr](docs/fr/README.md).

## Licence

GPL-3.0
