"""Step 5: prepare the photos and the data read by map/index.html.

Each satellite image is aligned with the aerial photo, in true colors. The page redraws the
shadows from the sun position and the roof depth found by measure_tanks.py, so the lines on the
map are the ones used in the calculation.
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

from measure_tanks import CENTER_SHIFT, DATA, NORTH, REFERENCE, WEST, clip_bright

MAP = DATA.parent / "map"
STEP = 4                    # m per pixel in the satellite images shown (10 m originally)
PHOTO_DAY = "2025-04-15"
PHOTO_SUN = (36.4, 105.9)   # elevation and azimuth, found from the shadows in the photo

t = pd.read_csv(DATA / "tanks.csv").set_index("id")
m = pd.read_csv(DATA / "tank_levels.csv")
m["day"] = m.date_utc.str[:10]
t = t.loc[sorted(m.id.unique())]
west, east, south, north = t.x.min() - 130, t.x.max() + 130, t.y.min() - 130, t.y.max() + 130
W, H = round(east - west), round(north - south)
aerial = sorted((DATA / "aerial").glob("cushing_*.tif"))[-1]


def write_jpg(file, a, quality):
    with rasterio.open(file, "w", driver="JPEG", width=a.shape[2], height=a.shape[1], count=3, dtype="uint8", quality=quality) as f:
        f.write(a)


def main():
    (MAP / "images").mkdir(parents=True, exist_ok=True)
    if not (MAP / "sharp_photo.jpg").exists():
        with rasterio.open(aerial) as r:
            write_jpg(MAP / "sharp_photo.jpg", r.read(window=from_bounds(west, south, east, north, r.transform),
                                                      out_shape=(3, H, W), resampling=Resampling.average), 82)

    # one image per day: the last one when two satellites passed
    ix = pd.read_csv(DATA / "image_index.csv")
    ix = ix[(ix.status == "clear") & ix.date_utc.str[:19].isin(m.date_utc)].sort_values("date_utc")
    ix = ix.groupby(ix.date_utc.str[:10]).tail(1)
    todo = [r for r in ix.itertuples() if not (MAP / f"images/{r.date_utc[:10]}.jpg").exists()]
    if todo:
        with rasterio.open(aerial) as r:
            photo = r.read(1, out_shape=(800, 750), resampling=Resampling.average).astype(float)
        with rasterio.open(REFERENCE) as r:
            ref = clip_bright(r.read(1).astype(float))
        base = phase_cross_correlation(clip_bright(photo), ref, upsample_factor=20)[0]
        X = west + (np.arange(round(W / STEP)) + 0.5) * W / round(W / STEP)
        Y = north - (np.arange(round(H / STEP)) + 0.5) * H / round(H / STEP)
    for row in todo:
        with rasterio.open(DATA / row.file) as r:
            img = r.read([1, 2, 3]).astype(float)
        shift = base + phase_cross_correlation(ref, clip_bright(img[0]), upsample_factor=20)[0]
        lines = (NORTH - Y - CENTER_SHIFT[1]) / 10 - shift[0] - 0.5
        cols = (X + CENTER_SHIFT[0] - WEST) / 10 - shift[1] - 0.5
        a = np.stack([map_coordinates(b, np.meshgrid(lines, cols, indexing="ij"), order=3, mode="nearest") for b in img])
        low, high = np.percentile(a, 0.5, axis=(1, 2)), np.percentile(a, 98.5)
        a = np.clip((a - low[:, None, None]) / (high - low[:, None, None]), 0, 1) ** 0.75
        write_jpg(MAP / f"images/{row.date_utc[:10]}.jpg", (255 * a).round().astype("uint8"), 85)

    p = m[m.date_utc.isin(ix.date_utc.str[:19])].pivot(index="id", columns="day", values="roof_depth_m").reindex(t.index)
    sharp = pd.read_csv(DATA / "sharp_photo_levels.csv").set_index("id").roof_depth_m.reindex(t.index)
    weight = t.diameter_m ** 2 * t.height_m
    full = (1 - sharp / t.height_m).clip(0, 1)
    total = pd.read_csv(DATA / "site_total.csv")
    total = total.groupby(total.date_utc.str[:10]).fill_pct.mean().round(1)
    stock = pd.read_csv(DATA / "official_stock.csv")
    log = pd.read_csv(DATA / "forecasts.csv").astype(object)
    num = lambda v, k=1: None if pd.isna(v) else round(float(v), k)
    data = [{"id": "site", "width": W, "height": H, "days": list(p.columns), "total": [total[d] for d in p.columns],
             "sun": [[round(r.sun_elevation, 1), round(r.sun_azimuth, 1)] for r in ix.itertuples()],
             "photo": {"day": PHOTO_DAY, "sun": PHOTO_SUN, "total": num(100 * (full * weight).sum() / weight[full.notna()].sum())},
             "stock": [[d, round(v, 2)] for d, v in zip(stock.date, stock.million_barrels) if d >= "2023-12-29"],
             "forecasts": [[r.week, r.last_official, r.forecast_stock, num(r.actual_stock, 3)] for r in log.itertuples()]}]
    data += [{"id": i, "x": round(r.x - west, 1), "y": round(north - r.y, 1), "d": r.diameter_m, "h": r.height_m,
              "sharp": num(sharp[i]), "depth": [num(v) for v in p.loc[i]]} for i, r in t.iterrows()]
    text = "[\n" + ",\n".join(json.dumps(x, separators=(",", ":")) for x in data) + "\n]\n"
    (MAP / "data.json").write_text(text)
    (MAP / "data.js").write_text("window.DATA = " + text)  # lets the page open with a double-click
    print(len(data) - 1, "tanks,", len(p.columns), "days,", len(todo), "new photos")


if __name__ == "__main__":
    main()
