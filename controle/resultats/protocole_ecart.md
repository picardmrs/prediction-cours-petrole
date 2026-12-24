# Écart WTI/Brent : règle écrite avant de voir les résultats (2026-12-23T23:10:35Z)

- Mesure du satellite inchangée. Prix au comptant EIA : WTI (RWTC) et Brent (RBRTE).
- Écart = 100 x log(WTI / Brent), en %. Départ : prix du vendredi, avec les seules images prises jusqu'au jeudi.
- Hypothèse : si le stock de Cushing monte, le pétrole américain baisse par rapport au Brent. On attend donc une corrélation négative.
- 6 tests : variation de la mesure sur 1 et 4 semaines, contre variation de l'écart 1, 2 et 4 semaines après.
- Période d'essai : 2017-2022. Période de contrôle : 2023-2026, regardée une seule fois.
- Comptage : 6 tests sur le prix déjà faits + 6 ici = 12. Seuil : p < 0,05 / 12 = 0,0042 (test bilatéral, tirages par blocs de 8 semaines).
- Un lien n'est retenu que si, pour le même test : p sous le seuil sur la période d'essai, signe négatif, et en contrôle signe négatif avec p < 0,05.
- Robustesse, sans pouvoir créer un résultat : même calcul sans mars à mai 2020 (prix WTI négatif en avril 2020), et avec les rangs.
- Référence, hors comptage : même calcul avec le vrai chiffre EIA connu la veille de sa publication, prix du mardi.
