"""Étapes 3 et 4 : estime le niveau de chaque réservoir à toit flottant.

Pour chaque réservoir et chaque image claire, on simule l'aspect du réservoir (toit éclairé,
ombre intérieure, ombre au sol) pour plusieurs profondeurs du toit, en tenant compte du soleil
et du flou du satellite. On garde la profondeur qui ressemble le plus à l'image.

Les réglages ci-dessous viennent des images et de la photo aérienne d'avril 2025.
Ils n'ont pas été choisis avec le stock officiel, qui sert seulement au contrôle.
Sorties : mesures.csv (par réservoir) et total_site.csv (tout le site).
"""
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from scipy.ndimage import gaussian_filter
from skimage.registration import phase_cross_correlation

DOSSIER = Path(__file__).resolve().parent.parent / "donnees"
OUEST, NORD = 699960, 3984200
DIAMETRE_MIN = 40
S = 5                      # sous-pixels de 2 m dans un pixel de 10 m
DECALAGE_CENTRE = (-1.5, -3.5)  # m, entre la photo aérienne et Sentinel-2
FLOU = 7.0                 # m
OMBRE_TOIT = 0.10          # luminosité de l'ombre intérieure / toit éclairé
OMBRE_SOL = 0.15           # luminosité de l'ombre au sol / sol éclairé
PROFONDEURS = np.arange(0, 20.1, 1.0)


def borner(a):
    return np.clip(a, 0, np.percentile(a, 97))


def reduire(masque, m):
    f = gaussian_filter(masque.astype(np.float32), FLOU * S / 10, mode="nearest")
    return f.reshape(m, S, m, S).mean((1, 3))


def profondeur(img, dec, x, y, diametre, hauteur, elev, azim):
    """Profondeur du toit sous le bord (m), ou None si le réservoir sort de l'image."""
    r = diametre / 2
    cx = (x + DECALAGE_CENTRE[0] - OUEST) / 10 - dec[1]
    cy = (NORD - y - DECALAGE_CENTRE[1]) / 10 - dec[0]
    n = int(np.ceil((r + 35) / 10))
    i0, j0, m = int(cy) - n, int(cx) - n, 2 * n + 1
    if i0 < 0 or j0 < 0 or i0 + m > img.shape[0] or j0 + m > img.shape[1]:
        return None
    g = (np.arange(m * S) + 0.5) / S
    X, Y = np.meshgrid((j0 + g - cx) * 10, -(i0 + g - cy) * 10)
    ux, uy, c = -np.sin(azim), -np.cos(azim), 1 / np.tan(elev)
    disque = X * X + Y * Y < r * r
    a, b = X * ux + Y * uy, X * uy - Y * ux
    bord = np.sqrt(np.clip(r * r - b * b, 0, None))
    au_sol = (np.abs(b) < r) & (a > 0) & (a < bord + hauteur * c) & ~disque
    zone = np.sqrt(X * X + Y * Y).reshape(m, S, m, S).mean((1, 3)) < r + 22
    v = img[i0:i0 + m, j0:j0 + m][zone]
    fond = (reduire(~disque & ~au_sol, m) + OMBRE_SOL * reduire(au_sol, m))[zone]
    erreurs = []
    for h in PROFONDEURS:
        clair = disque & ((X - ux * h * c) ** 2 + (Y - uy * h * c) ** 2 < r * r)
        toit = (reduire(clair, m) + OMBRE_TOIT * reduire(disque & ~clair, m))[zone]
        A = np.stack([fond, toit], 1)
        coef = np.linalg.lstsq(A, v, rcond=None)[0]
        erreurs.append(((v - A @ coef) ** 2).sum())
    i = int(np.argmin(erreurs))
    h = PROFONDEURS[i]
    if 0 < i < len(PROFONDEURS) - 1:
        e0, e1, e2 = erreurs[i - 1:i + 2]
        h += 0.5 * (e0 - e2) / (e0 - 2 * e1 + e2)
    return h


def traiter_image(args):
    l, dec, t = args
    with rasterio.open(DOSSIER / l.fichier) as s:
        img = s.read(4).astype(float)  # proche infrarouge
    elev, azim = np.radians(l.hauteur_soleil), np.radians(l.azimut_soleil)
    res = []
    for r in t.itertuples():
        h = profondeur(img, dec, r.x, r.y, r.diametre_m, r.hauteur_m, elev, azim)
        if h is not None:
            res.append((l.date_utc[:19], r.id, h, 100 * np.clip(1 - h / r.hauteur_m, 0, 1)))
    return res


def main():
    t = pd.read_csv(DOSSIER / "reservoirs.csv")
    t = t[(t.toit == "flottant") & (t.diametre_m >= DIAMETRE_MIN)]
    ix = pd.read_csv(DOSSIER / "index_images.csv")
    ix = ix[ix.statut == "claire"]
    sortie = DOSSIER / "mesures.csv"
    ancien = pd.read_csv(sortie) if sortie.exists() else None
    a_faire = ix if ancien is None else ix[~ix.date_utc.str[:19].isin(ancien.date_utc)]
    # recalage de chaque image, d'abord sur une image de référence puis sur la photo aérienne
    photo_f = sorted((DOSSIER / "aerien").glob("cushing_*.tif"))[-1]
    with rasterio.open(photo_f) as s:
        photo = s.read(1, out_shape=(800, 750), resampling=Resampling.average).astype(float)
    with rasterio.open(DOSSIER / "images/2026-12-19_S2C_14SQE_20261219_0_L2A.tif") as s:
        ref = borner(s.read(1).astype(float))
    base = phase_cross_correlation(borner(photo), ref, upsample_factor=20)[0]
    taches = []
    for l in a_faire.itertuples(index=False):
        with rasterio.open(DOSSIER / l.fichier) as s:
            rouge = borner(s.read(1).astype(float))
        taches.append((pd.Series(l._asdict()), base + phase_cross_correlation(ref, rouge, upsample_factor=20)[0], t))
    with Pool() as p:
        lignes = [x for r in p.imap(traiter_image, taches) for x in r]
    m = pd.DataFrame(lignes, columns=["date_utc", "id", "profondeur_toit_m", "remplissage_pct"]).round(2)
    if ancien is not None:
        m = pd.concat([ancien, m]).sort_values(["date_utc", "id"])
    m.to_csv(sortie, index=False)
    m = m.merge(t[["id", "diametre_m", "hauteur_m"]], on="id")
    m["poids"] = m.diametre_m ** 2 * m.hauteur_m
    m["produit"] = m.remplissage_pct * m.poids
    g = m.groupby("date_utc")[["produit", "poids"]].sum()
    (g.produit / g.poids).round(2).rename("remplissage_pct").to_csv(DOSSIER / "total_site.csv")
    print(len(taches), "nouvelles images ;", len(g), "images au total")


if __name__ == "__main__":
    main()
