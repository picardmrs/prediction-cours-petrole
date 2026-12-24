"""Étape 1 : récupère les images Sentinel-2 de Cushing et repère les images claires.

Usage : python recuperer_images.py [--debut 2025-12-01] [--fin 2026-12-31]
Relançable à volonté : les passages déjà traités ne sont pas téléchargés de nouveau.
"""
import argparse
import csv
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

SOURCE = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/"
TUILE = "sentinel-s2-l2a-cogs/14/S/QE"
# Zone des réservoirs, en mètres (EPSG:32614) : ouest, sud, est, nord
ZONE = (699960, 3976200, 707460, 3984200)
BANDES = ["B04", "B03", "B02", "B08"]  # rouge, vert, bleu, proche infrarouge : 10 m
NUAGES = [3, 8, 9, 10]  # classes SCL : ombre de nuage, nuages, cirrus
SEUIL_NUAGES = 0.05
SEUIL_NEIGE = 0.05  # la neige blanchit le sol et les toits : ombres illisibles
DOSSIER = Path(__file__).resolve().parent.parent / "donnees"
IMAGES = DOSSIER / "images"
INDEX = DOSSIER / "index_images.csv"
CHAMPS = ["date_utc", "passage", "statut", "part_nuages", "part_neige", "part_vide",
          "hauteur_soleil", "azimut_soleil", "decalage_applique", "fichier"]


def lire(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def lister(annee, mois):
    xml = lire(f"{SOURCE}?list-type=2&delimiter=/&prefix={TUILE}/{annee}/{mois}/").decode()
    return re.findall(r"<Prefix>([^<]*_L2A/)</Prefix>", xml)


def traiter(prefixe):
    nom = prefixe.rstrip("/").split("/")[-1]
    base = SOURCE + prefixe
    p = json.loads(lire(f"{base}{nom}.json"))["properties"]
    ligne = dict.fromkeys(CHAMPS, "")
    ligne.update(date_utc=p["datetime"], passage=nom,
                 hauteur_soleil=p.get("view:sun_elevation", ""),
                 azimut_soleil=p.get("view:sun_azimuth", ""),
                 decalage_applique=p.get("earthsearch:boa_offset_applied", ""))
    with rasterio.open(base + "SCL.tif") as r:
        scl = r.read(1, window=from_bounds(*ZONE, r.transform))
    vide = float((scl == 0).mean())
    nuages = float(np.isin(scl, NUAGES).mean())
    ligne.update(part_vide=round(vide, 3), part_nuages=round(nuages, 3),
                 part_neige=round(float((scl == 11).mean()), 3))
    if vide > 0.01:
        ligne["statut"] = "hors zone"
        return ligne
    if nuages > SEUIL_NUAGES:
        ligne["statut"] = "nuageuse"
        return ligne
    if ligne["part_neige"] > SEUIL_NEIGE:
        ligne["statut"] = "neige"
        return ligne
    couches = []
    for b in BANDES:
        with rasterio.open(f"{base}{b}.tif") as r:
            f = from_bounds(*ZONE, r.transform)
            couches.append(r.read(1, window=f))
            profil = dict(driver="GTiff", crs=r.crs, transform=r.window_transform(f),
                          dtype=r.dtypes[0], nodata=r.nodata)
    img = np.stack(couches)
    fichier = IMAGES / f"{p['datetime'][:10]}_{nom}.tif"
    profil.update(count=len(BANDES), height=img.shape[1], width=img.shape[2], compress="deflate")
    with rasterio.MemoryFile() as m:
        with m.open(**profil) as w:
            w.write(img)
            w.descriptions = tuple(BANDES)
        fichier.write_bytes(m.read())
    ligne.update(statut="claire", fichier=f"images/{fichier.name}")
    return ligne


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--debut", type=date.fromisoformat, default=date(date.today().year - 1, date.today().month, 1))
    a.add_argument("--fin", type=date.fromisoformat, default=date.today())
    o = a.parse_args()
    IMAGES.mkdir(exist_ok=True)
    lignes = {}
    if INDEX.exists():
        with INDEX.open(encoding="utf-8") as f:
            lignes = {l["passage"]: l for l in csv.DictReader(f)}
    mois = [(n // 12, n % 12 + 1) for n in range(o.debut.year * 12 + o.debut.month - 1,
                                                 o.fin.year * 12 + o.fin.month)]
    with ThreadPoolExecutor(24) as ex:
        prefixes = [p for l in ex.map(lambda m: lister(*m), mois) for p in l]
        a_faire = []
        for p in prefixes:
            nom = p.rstrip("/").split("/")[-1]
            j = date.fromisoformat(re.sub(r"(\d{4})(\d\d)(\d\d)", r"\1-\2-\3", nom.split("_")[2]))
            if nom not in lignes and o.debut <= j <= o.fin:
                a_faire.append(p)

        def essai(p):
            for n in range(3):
                try:
                    return traiter(p)
                except Exception as e:
                    err = e
            print("ECHEC", p, err)

        for l in ex.map(essai, a_faire):
            if l:
                lignes[l["passage"]] = l
    with INDEX.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CHAMPS)
        w.writeheader()
        w.writerows(sorted(lignes.values(), key=lambda l: l["date_utc"]))
    compte = {}
    for l in lignes.values():
        compte[l["statut"]] = compte.get(l["statut"], 0) + 1
    print(len(a_faire), "nouveaux passages ;", compte)


if __name__ == "__main__":
    main()
