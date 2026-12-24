"""Étape 2 : télécharge la photo aérienne NAIP la plus récente de Cushing (environ 60 cm par pixel)."""
import json
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT

from recuperer_images import ZONE

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
JETON = "https://planetarycomputer.microsoft.com/api/sas/v1/token/naip"
EMPRISE = [-96.783, 35.905, -96.70, 35.978]  # longitude/latitude
PIXEL = 0.6
SORTIE = Path(__file__).resolve().parent.parent / "donnees" / "aerien"


def lire_json(url, corps=None):
    r = urllib.request.Request(url, json.dumps(corps).encode() if corps else None,
                               {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as f:
        return json.load(f)


def main():
    scenes = lire_json(STAC, {"collections": ["naip"], "bbox": EMPRISE, "limit": 200})["features"]
    dernier = max(s["properties"]["datetime"][:10] for s in scenes)
    scenes = [s for s in scenes if s["properties"]["datetime"][:10] == dernier]
    jeton = lire_json(JETON)["token"]
    o, s, e, n = ZONE
    t = from_origin(o, n, PIXEL, PIXEL)
    h, l = round((n - s) / PIXEL), round((e - o) / PIXEL)
    img = np.zeros((3, h, l), "uint8")
    for sc in scenes:
        with rasterio.open(f"{sc['assets']['image']['href']}?{jeton}") as r, \
             WarpedVRT(r, crs="EPSG:32614", transform=t, width=l, height=h,
                       resampling=Resampling.bilinear) as v:
            a = v.read([1, 2, 3])
        vide = img.max(0) == 0
        img[:, vide] = a[:, vide]
        print(sc["id"], flush=True)
    SORTIE.mkdir(exist_ok=True)
    f = SORTIE / f"cushing_{dernier}.tif"
    with rasterio.MemoryFile() as m:
        with m.open(driver="GTiff", crs="EPSG:32614", transform=t, height=h, width=l, count=3,
                    dtype="uint8", compress="jpeg", photometric="ycbcr", tiled=True) as w:
            w.write(img)
        f.write_bytes(m.read())
    print(f, "part vide", (img.max(0) == 0).mean())


if __name__ == "__main__":
    main()
