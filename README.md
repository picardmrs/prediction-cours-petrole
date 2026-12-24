# Prédiction du cours du pétrole par satellite

Ce projet estime le remplissage des réservoirs de pétrole de Cushing (Oklahoma, États-Unis) grâce à leur ombre vue par satellite.

## L'idée en une minute

Beaucoup de grands réservoirs ont un toit qui flotte sur le pétrole.

- Réservoir plein : le toit est en haut, il y a peu d'ombre dessus.
- Réservoir vide : le toit est en bas, le bord fait une grande ombre dessus.

On connaît la position du soleil, donc la largeur de l'ombre donne la profondeur du toit, puis le pourcentage de remplissage.

## Voir la carte sur ton ordinateur

Aucune installation et aucune clé ne sont nécessaires.

1. Sur la page GitHub du projet, clique sur **Code**, puis **Download ZIP**, et ouvre le fichier ZIP téléchargé.
2. Ouvre le dossier `visualiseur`.
3. Double-clique sur `index.html`. La carte s'ouvre dans ton navigateur.

Sur la carte :

- **trait blanc** : le bord du réservoir ;
- **trait rose** : l'ombre sur le toit. Plus elle est large, plus le réservoir est vide ;
- **trait bleu** : l'ombre au sol ;
- le menu de droite permet de changer de date et de passer à la photo nette. Clique sur un réservoir pour voir son historique.

## Récupérer les nouvelles images toi-même

Il faut Python 3.11 ou plus récent ([python.org](https://www.python.org/downloads/)) et une clé gratuite de l'EIA, l'agence américaine de l'énergie ([demande de clé](https://www.eia.gov/opendata/register.php)).

Sur Mac, ouvre l'application Terminal, tape `cd ` (avec une espace), glisse le dossier du projet dans la fenêtre et appuie sur Entrée. Ensuite, lance ces lignes une par une :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export EIA_API_KEY="colle_ta_clé_ici"
python3 mise_a_jour.py
```

Puis rouvre `visualiseur/index.html`. Ne mets jamais ta clé dans un fichier du projet.

## Ce que le projet sait faire, et ce qu'il ne sait pas faire

| Question | Résultat |
|---|---|
| La mesure suit-elle le stock officiel ? | Oui, corrélation de 0,85 de 2024 à 2026 |
| Aide-t-elle à prévoir le prochain stock officiel ? | Oui, erreur de 1,09 million de barils contre 1,22 en recopiant le dernier chiffre (232 semaines, 2017 à 2023) |
| Prévoit-elle le prix du pétrole ? | Aucun lien trouvé en 12 essais |

Pour un seul réservoir, l'écart typique avec la photo nette est d'environ 15 points, car un pixel du satellite fait 10 m. Le total du site est plus fiable. Ce projet est une expérience : **il ne faut pas l'utiliser pour acheter ou vendre.**

## Comment c'est rangé

| Élément | Contenu |
|---|---|
| `visualiseur/` | la carte : double-clique sur `index.html` |
| `code/` | les programmes, un par étape |
| `donnees/` | la liste des réservoirs, les mesures, le stock officiel, les prévisions et les photos |
| `controle/` | les tests sur les années 2017 à 2023 et sur le prix, avec leurs résultats |
| `mise_a_jour.py` | lance toutes les étapes à la suite |
| `requirements.txt` | les outils Python à installer |
| `LICENSE` | la licence MIT |

Dans `code/`, les étapes se suivent dans cet ordre :

1. `recuperer_images.py` télécharge les images satellites sans nuages.
2. `mesurer_ombres.py` calcule le niveau de chaque réservoir.
3. `comparer_stock.py` compare la mesure au stock officiel.
4. `prevision.py` prévoit le prochain stock officiel.
5. `preparer_visualiseur.py` prépare la carte.

`recuperer_photo_aerienne.py` a servi une seule fois, pour la photo nette. Les images satellites brutes sont trop lourdes pour être fournies : seule l'image de référence l'est, et les nouvelles se téléchargent toutes seules.

## Sources

- Images Copernicus Sentinel-2, via Element 84 et AWS
- Photo aérienne NAIP du 15 avril 2025, USDA, via Planetary Computer
- Inventaire de réservoirs de Robinson et al., licence CC BY 4.0
- Stock et prix : U.S. Energy Information Administration (EIA)

## Licence

Le code est sous [licence MIT](LICENSE) : chacun peut l'utiliser, le modifier et le partager. Les données et les photos gardent la licence de leur source, indiquée ci-dessus.
