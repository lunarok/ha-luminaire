# Luminaire

*[Read in English](README.md)*

Une intégration Home Assistant qui fait de plusieurs ampoules une seule
lumière fiable, un **luminaire** :

- elle tient compte de ce que sait faire chaque ampoule (flux lumineux, plage
  de températures de couleur, couleur ou non, niveau minimum, comportement à
  l'allumage) ;
- elle envoie l'ordre à chaque ampoule et **vérifie que chacune l'a suivi**,
  en relançant celles qui ne l'ont pas fait.

> **État : premières versions (0.0.x).** La lumière du luminaire fonctionne :
> un ordre par ampoule, vérification et relances, même niveau pour toutes les
> ampoules, ampoules masquées. Testez-la d'abord sur un groupe peu critique.

## Feuille de route

1. **0.1** : lumière du luminaire, un ordre par ampoule envoyé en parallèle,
   vérification et relances, même niveau pour toutes les ampoules, intersection
   des plages de température, ampoules membres masquées, réparations,
   diagnostics.
2. **0.2** : répartition par flux (ampoules de puissances différentes), mode
   bas niveau, réglages par ampoule (correction de température, allumage sans
   transition, niveau de démarrage), puissance et énergie estimées,
   surveillance continue, reprise d'un groupe de lumières Home Assistant
   existant (avec un aperçu de ce qui va changer).
3. **0.3** : envoi rapide par groupe radio puis vérification de chaque
   ampoule, actions `set_member_level` et `identify`.

## Installation

Par HACS, en dépôt personnalisé (`lunarok/ha-luminaire`, catégorie
*Intégration*), puis *Paramètres > Appareils et services > Ajouter une
intégration > Luminaire*.

## Documentation

Voir [docs/fr](docs/fr/README.md).

## Licence

GPL-3.0
