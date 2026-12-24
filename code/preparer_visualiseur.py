"""Étape 6 : prépare les photos et les données lues par visualiseur/index.html.

Chaque image satellite est recalée sur le plan de la photo aérienne, en vraies couleurs.
La page redessine les ombres à partir du soleil et de la profondeur du toit mesurée par
mesurer_ombres.py : ce sont les mêmes traits que ceux du calcul.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from scipy.ndimage import map_coordinates
from skimage.registration import phase_cross_correlation

from mesurer_ombres import DECALAGE_CENTRE, NORD, OUEST, borner

D = Path(__file__).resolve().parent.parent / "donnees"
V = D.parent / "visualiseur"
PAS = 4                       # m par pixel des images satellites affichées (10 m à l'origine)
JOUR_PHOTO = "2025-04-15"
SOLEIL_PHOTO = (36.4, 105.9)  # hauteur et azimut, retrouvés d'après les ombres de la photo

t = pd.read_csv(D / "reservoirs.csv").set_index("id")
m = pd.read_csv(D / "mesures.csv")
m["jour"] = m.date_utc.str[:10]
t = t.loc[sorted(m.id.unique())]
o, e, s, n = t.x.min() - 130, t.x.max() + 130, t.y.min() - 130, t.y.max() + 130
L, H = round(e - o), round(n - s)
aerienne = sorted((D / "aerien").glob("cushing_*.tif"))[-1]


def ecrire(fichier, a, qualite):
    with rasterio.open(fichier, "w", driver="JPEG", width=a.shape[2], height=a.shape[1], count=3, dtype="uint8", quality=qualite) as f:
        f.write(a)


def main():
    (V / "images").mkdir(parents=True, exist_ok=True)
    if not (V / "photo_nette.jpg").exists():
        with rasterio.open(aerienne) as r:
            ecrire(V / "photo_nette.jpg", r.read(window=from_bounds(o, s, e, n, r.transform), out_shape=(3, H, L),
                                                 resampling=Resampling.average), 82)

    # une image par jour, la dernière quand deux satellites sont passés
    ix = pd.read_csv(D / "index_images.csv")
    ix = ix[(ix.statut == "claire") & ix.date_utc.str[:19].isin(m.date_utc)].sort_values("date_utc")
    ix = ix.groupby(ix.date_utc.str[:10]).tail(1)
    a_faire = [l for l in ix.itertuples() if not (V / f"images/{l.date_utc[:10]}.jpg").exists()]
    if a_faire:
        with rasterio.open(aerienne) as r:
            photo = r.read(1, out_shape=(800, 750), resampling=Resampling.average).astype(float)
        with rasterio.open(D / "images/2026-12-19_S2C_14SQE_20261219_0_L2A.tif") as r:
            ref = borner(r.read(1).astype(float))
        base = phase_cross_correlation(borner(photo), ref, upsample_factor=20)[0]
        X = o + (np.arange(round(L / PAS)) + 0.5) * L / round(L / PAS)
        Y = n - (np.arange(round(H / PAS)) + 0.5) * H / round(H / PAS)
    for l in a_faire:
        with rasterio.open(D / l.fichier) as r:
            img = r.read([1, 2, 3]).astype(float)
        dec = base + phase_cross_correlation(ref, borner(img[0]), upsample_factor=20)[0]
        lig = (NORD - Y - DECALAGE_CENTRE[1]) / 10 - dec[0] - 0.5
        col = (X + DECALAGE_CENTRE[0] - OUEST) / 10 - dec[1] - 0.5
        a = np.stack([map_coordinates(b, np.meshgrid(lig, col, indexing="ij"), order=3, mode="nearest") for b in img])
        bas, haut = np.percentile(a, 0.5, axis=(1, 2)), np.percentile(a, 98.5)
        a = np.clip((a - bas[:, None, None]) / (haut - bas[:, None, None]), 0, 1) ** 0.75
        ecrire(V / f"images/{l.date_utc[:10]}.jpg", (255 * a).round().astype("uint8"), 85)

    p = m[m.date_utc.isin(ix.date_utc.str[:19])].pivot(index="id", columns="jour", values="profondeur_toit_m").reindex(t.index)
    nette = pd.read_csv(D / "mesures_photo_nette.csv").set_index("id").profondeur_toit_m.reindex(t.index)
    poids = t.diametre_m ** 2 * t.hauteur_m
    plein = (1 - nette / t.hauteur_m).clip(0, 1)
    tot = pd.read_csv(D / "total_site.csv")
    tot = tot.groupby(tot.date_utc.str[:10]).remplissage_pct.mean().round(1)
    off = pd.read_csv(D / "stock_officiel.csv")
    prev = pd.read_csv(D / "previsions.csv").astype(object)
    vide = lambda v, k=1: None if pd.isna(v) else round(float(v), k)
    data = [{"k": "site", "largeur": L, "hauteur": H, "jours": list(p.columns), "total": [tot[j] for j in p.columns],
             "soleil": [[round(l.hauteur_soleil, 1), round(l.azimut_soleil, 1)] for l in ix.itertuples()],
             "photo": {"jour": JOUR_PHOTO, "soleil": SOLEIL_PHOTO, "total": vide(100 * (plein * poids).sum() / poids[plein.notna()].sum())},
             "stock": [[d, round(v, 2)] for d, v in zip(off.date, off.stock_mbarils) if d >= "2023-12-29"],
             "previsions": [[r.semaine, r.dernier_officiel, r.stock_prevu, vide(r.stock_reel, 3)] for r in prev.itertuples()]}]
    data += [{"k": i, "x": round(r.x - o, 1), "y": round(n - r.y, 1), "d": r.diametre_m, "h": r.hauteur_m,
              "n": vide(nette[i]), "p": [vide(v) for v in p.loc[i]]} for i, r in t.iterrows()]
    texte = "[\n" + ",\n".join(json.dumps(x, separators=(",", ":")) for x in data) + "\n]\n"
    (V / "donnees.json").write_text(texte)
    (V / "donnees.js").write_text("window.DONNEES = " + texte)  # pour ouvrir la page par un double-clic
    print(len(data) - 1, "réservoirs,", len(p.columns), "jours,", len(a_faire), "nouvelles photos")


if __name__ == "__main__":
    main()
