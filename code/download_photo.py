"""Used once: download the latest sharp NAIP aerial photo of Cushing (about 60 cm per pixel)."""
import json
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT

from download_images import AREA

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/naip"
BOX = [-96.783, 35.905, -96.70, 35.978]  # longitude/latitude
PIXEL = 0.6
OUTPUT = Path(__file__).resolve().parent.parent / "data" / "aerial"


def read_json(url, body=None):
    r = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                               {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as f:
        return json.load(f)


def main():
    scenes = read_json(STAC, {"collections": ["naip"], "bbox": BOX, "limit": 200})["features"]
    latest = max(s["properties"]["datetime"][:10] for s in scenes)
    scenes = [s for s in scenes if s["properties"]["datetime"][:10] == latest]
    token = read_json(TOKEN)["token"]
    west, south, east, north = AREA
    t = from_origin(west, north, PIXEL, PIXEL)
    h, w = round((north - south) / PIXEL), round((east - west) / PIXEL)
    img = np.zeros((3, h, w), "uint8")
    for sc in scenes:
        with rasterio.open(f"{sc['assets']['image']['href']}?{token}") as r, \
             WarpedVRT(r, crs="EPSG:32614", transform=t, width=w, height=h,
                       resampling=Resampling.bilinear) as v:
            a = v.read([1, 2, 3])
        empty = img.max(0) == 0
        img[:, empty] = a[:, empty]
        print(sc["id"], flush=True)
    OUTPUT.mkdir(exist_ok=True)
    f = OUTPUT / f"cushing_{latest}.tif"
    with rasterio.MemoryFile() as m:
        with m.open(driver="GTiff", crs="EPSG:32614", transform=t, height=h, width=w, count=3,
                    dtype="uint8", compress="jpeg", photometric="ycbcr", tiled=True) as out:
            out.write(img)
        f.write_bytes(m.read())
    print(f, "empty share", (img.max(0) == 0).mean())


if __name__ == "__main__":
    main()
