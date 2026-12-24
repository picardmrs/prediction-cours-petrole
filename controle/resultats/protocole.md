# Contrôle sur les années anciennes : règle écrite avant de voir les résultats

- Figé le 2026-12-23T22:57:56Z. Empreinte de mesurer_ombres.py : 7d7e1e6f25810536 ; reservoirs.csv : 64fcc4d19fd31ed7.
- Années jugées : toutes celles disponibles de 2017 à 2023. Aucune n'a servi aux réglages.
- Mesure : mêmes réservoirs, mêmes réglages, même lissage de 8 jours, images prises avant la publication du mercredi.
- Règle de prévision : pente et base apprises sur 2024-2025, sans nouvel ajustement.
- Critère principal : erreur moyenne face au report du dernier chiffre officiel, avec un intervalle à 95 % (tirages par blocs de 8 semaines). L'avantage est prouvé seulement si tout l'intervalle est au-dessus de zéro.
- Critères secondaires : corrélation du niveau et des variations, par année.
- Prix (WTI, prix au comptant EIA) : variation du logarithme du prix à 1, 2 et 4 semaines après une image connue. Signal testé : variation de notre mesure sur une semaine, et sur quatre semaines. Hypothèse : un stock qui monte annonce un prix qui baisse. 6 tests en tout, seuil corrigé 0,05 / 6. Aucun ordre d'achat ou de vente.
- Limite connue : la liste des réservoirs vient de photos de 2019 et 2025. Des réservoirs construits ou démolis avant peuvent fausser les premières années.

## Ajout du 2026-12-23T23:06:50Z, avant toute comparaison avec le stock ou le prix

Contrôle des images seules, règle appliquée à toutes les années :
- Images du 08/02/2022 et du 18/02/2022 : le fournisseur a laissé un décalage de 1000 dans les 4 couleurs (image prise après le 25/01/2022, marquée « non corrigée »). On le retire.
- Images voilées que le filtre des nuages a laissées passer : on écarte toute image dont la luminosité médiane en proche infrarouge dépasse 5000 (cas connu : 20/12/2022).
- Le résultat sans ces corrections sera donné aussi.
