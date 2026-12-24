"""Step 1: download the Sentinel-2 images of Cushing and keep the clear ones.

Usage: python download_images.py [--start 2025-12-01] [--end 2026-12-31]
Safe to run again: images already checked are skipped.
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
TILE = "sentinel-s2-l2a-cogs/14/S/QE"
# Tank area in meters (EPSG:32614): west, south, east, north
AREA = (699960, 3976200, 707460, 3984200)
BANDS = ["B04", "B03", "B02", "B08"]  # red, green, blue, near infrared: 10 m
CLOUDS = [3, 8, 9, 10]  # SCL classes: cloud shadow, clouds, cirrus
MAX_CLOUDS = 0.05
MAX_SNOW = 0.05  # snow whitens the ground and the roofs, so shadows cannot be read
DATA = Path(__file__).resolve().parent.parent / "data"
IMAGES = DATA / "images"
INDEX = DATA / "image_index.csv"
FIELDS = ["date_utc", "scene", "status", "cloud_share", "snow_share", "empty_share",
          "sun_elevation", "sun_azimuth", "offset_applied", "file"]


def read(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def list_scenes(year, month):
    xml = read(f"{SOURCE}?list-type=2&delimiter=/&prefix={TILE}/{year}/{month}/").decode()
    return re.findall(r"<Prefix>([^<]*_L2A/)</Prefix>", xml)


def process(prefix):
    name = prefix.rstrip("/").split("/")[-1]
    base = SOURCE + prefix
    p = json.loads(read(f"{base}{name}.json"))["properties"]
    row = dict.fromkeys(FIELDS, "")
    row.update(date_utc=p["datetime"], scene=name,
               sun_elevation=p.get("view:sun_elevation", ""),
               sun_azimuth=p.get("view:sun_azimuth", ""),
               offset_applied=p.get("earthsearch:boa_offset_applied", ""))
    with rasterio.open(base + "SCL.tif") as r:
        scl = r.read(1, window=from_bounds(*AREA, r.transform))
    empty = float((scl == 0).mean())
    clouds = float(np.isin(scl, CLOUDS).mean())
    row.update(empty_share=round(empty, 3), cloud_share=round(clouds, 3),
               snow_share=round(float((scl == 11).mean()), 3))
    if empty > 0.01:
        row["status"] = "outside"
        return row
    if clouds > MAX_CLOUDS:
        row["status"] = "cloudy"
        return row
    if row["snow_share"] > MAX_SNOW:
        row["status"] = "snow"
        return row
    layers = []
    for b in BANDS:
        with rasterio.open(f"{base}{b}.tif") as r:
            w = from_bounds(*AREA, r.transform)
            layers.append(r.read(1, window=w))
            profile = dict(driver="GTiff", crs=r.crs, transform=r.window_transform(w),
                           dtype=r.dtypes[0], nodata=r.nodata)
    img = np.stack(layers)
    file = IMAGES / f"{p['datetime'][:10]}_{name}.tif"
    profile.update(count=len(BANDS), height=img.shape[1], width=img.shape[2], compress="deflate")
    with rasterio.MemoryFile() as m:
        with m.open(**profile) as w:
            w.write(img)
            w.descriptions = tuple(BANDS)
        file.write_bytes(m.read())
    row.update(status="clear", file=f"images/{file.name}")
    return row


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--start", type=date.fromisoformat, default=date(date.today().year - 1, date.today().month, 1))
    a.add_argument("--end", type=date.fromisoformat, default=date.today())
    o = a.parse_args()
    IMAGES.mkdir(exist_ok=True)
    rows = {}
    if INDEX.exists():
        with INDEX.open(encoding="utf-8") as f:
            rows = {r["scene"]: r for r in csv.DictReader(f)}
    months = [(n // 12, n % 12 + 1) for n in range(o.start.year * 12 + o.start.month - 1,
                                                   o.end.year * 12 + o.end.month)]
    with ThreadPoolExecutor(24) as ex:
        prefixes = [p for found in ex.map(lambda m: list_scenes(*m), months) for p in found]
        todo = []
        for p in prefixes:
            name = p.rstrip("/").split("/")[-1]
            day = date.fromisoformat(re.sub(r"(\d{4})(\d\d)(\d\d)", r"\1-\2-\3", name.split("_")[2]))
            if name not in rows and o.start <= day <= o.end:
                todo.append(p)

        def attempt(p):
            for n in range(3):
                try:
                    return process(p)
                except Exception as e:
                    err = e
            print("FAILED", p, err)

        for row in ex.map(attempt, todo):
            if row:
                rows[row["scene"]] = row
    with INDEX.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(sorted(rows.values(), key=lambda r: r["date_utc"]))
    count = {}
    for row in rows.values():
        count[row["status"]] = count.get(row["status"], 0) + 1
    print(len(todo), "new scenes;", count)


if __name__ == "__main__":
    main()
