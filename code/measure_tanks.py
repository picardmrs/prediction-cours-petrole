"""Step 2: estimate the level of each floating-roof tank from its shadow.

For each tank and each clear image, we simulate how the tank should look (sunlit roof, shadow on
the roof, shadow on the ground) for several roof depths, using the sun position and the blur of
the satellite. We keep the depth that looks most like the image.

The settings below come from the images and the April 2025 aerial photo. They were not chosen
with the official stock, which is only used as a check.
Output: tank_levels.csv (each tank) and site_total.csv (whole site).
"""
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from scipy.ndimage import gaussian_filter
from skimage.registration import phase_cross_correlation

DATA = Path(__file__).resolve().parent.parent / "data"
REFERENCE = DATA / "images/2026-12-19_S2C_14SQE_20261219_0_L2A.tif"
WEST, NORTH = 699960, 3984200
MIN_DIAMETER = 40
S = 5                         # 2 m sub-pixels in a 10 m pixel
CENTER_SHIFT = (-1.5, -3.5)   # m, between the aerial photo and Sentinel-2
BLUR = 7.0                    # m
ROOF_SHADOW = 0.10            # brightness: shadow on the roof / sunlit roof
GROUND_SHADOW = 0.15          # brightness: shadow on the ground / sunlit ground
DEPTHS = np.arange(0, 20.1, 1.0)


def clip_bright(a):
    return np.clip(a, 0, np.percentile(a, 97))


def to_pixels(mask, m):
    f = gaussian_filter(mask.astype(np.float32), BLUR * S / 10, mode="nearest")
    return f.reshape(m, S, m, S).mean((1, 3))


def roof_depth(img, shift, x, y, diameter, height, elev, azim):
    """Depth of the roof below the rim (m), or None if the tank is outside the image."""
    r = diameter / 2
    cx = (x + CENTER_SHIFT[0] - WEST) / 10 - shift[1]
    cy = (NORTH - y - CENTER_SHIFT[1]) / 10 - shift[0]
    n = int(np.ceil((r + 35) / 10))
    i0, j0, m = int(cy) - n, int(cx) - n, 2 * n + 1
    if i0 < 0 or j0 < 0 or i0 + m > img.shape[0] or j0 + m > img.shape[1]:
        return None
    g = (np.arange(m * S) + 0.5) / S
    X, Y = np.meshgrid((j0 + g - cx) * 10, -(i0 + g - cy) * 10)
    ux, uy, c = -np.sin(azim), -np.cos(azim), 1 / np.tan(elev)
    disk = X * X + Y * Y < r * r
    a, b = X * ux + Y * uy, X * uy - Y * ux
    edge = np.sqrt(np.clip(r * r - b * b, 0, None))
    ground = (np.abs(b) < r) & (a > 0) & (a < edge + height * c) & ~disk
    zone = np.sqrt(X * X + Y * Y).reshape(m, S, m, S).mean((1, 3)) < r + 22
    v = img[i0:i0 + m, j0:j0 + m][zone]
    around = (to_pixels(~disk & ~ground, m) + GROUND_SHADOW * to_pixels(ground, m))[zone]
    errors = []
    for h in DEPTHS:
        lit = disk & ((X - ux * h * c) ** 2 + (Y - uy * h * c) ** 2 < r * r)
        roof = (to_pixels(lit, m) + ROOF_SHADOW * to_pixels(disk & ~lit, m))[zone]
        A = np.stack([around, roof], 1)
        coef = np.linalg.lstsq(A, v, rcond=None)[0]
        errors.append(((v - A @ coef) ** 2).sum())
    i = int(np.argmin(errors))
    h = DEPTHS[i]
    if 0 < i < len(DEPTHS) - 1:
        e0, e1, e2 = errors[i - 1:i + 2]
        h += 0.5 * (e0 - e2) / (e0 - 2 * e1 + e2)
    return h


def process_image(args):
    row, shift, tanks = args
    with rasterio.open(DATA / row.file) as s:
        img = s.read(4).astype(float)  # near infrared
    elev, azim = np.radians(row.sun_elevation), np.radians(row.sun_azimuth)
    out = []
    for t in tanks.itertuples():
        h = roof_depth(img, shift, t.x, t.y, t.diameter_m, t.height_m, elev, azim)
        if h is not None:
            out.append((row.date_utc[:19], t.id, h, 100 * np.clip(1 - h / t.height_m, 0, 1)))
    return out


def main():
    t = pd.read_csv(DATA / "tanks.csv")
    t = t[(t.roof == "floating") & (t.diameter_m >= MIN_DIAMETER)]
    ix = pd.read_csv(DATA / "image_index.csv")
    ix = ix[ix.status == "clear"]
    output = DATA / "tank_levels.csv"
    old = pd.read_csv(output) if output.exists() else None
    todo = ix if old is None else ix[~ix.date_utc.str[:19].isin(old.date_utc)]
    # align each image, first with a reference image, then with the aerial photo
    photo_file = sorted((DATA / "aerial").glob("cushing_*.tif"))[-1]
    with rasterio.open(photo_file) as s:
        photo = s.read(1, out_shape=(800, 750), resampling=Resampling.average).astype(float)
    with rasterio.open(REFERENCE) as s:
        ref = clip_bright(s.read(1).astype(float))
    base = phase_cross_correlation(clip_bright(photo), ref, upsample_factor=20)[0]
    tasks = []
    for row in todo.itertuples(index=False):
        with rasterio.open(DATA / row.file) as s:
            red = clip_bright(s.read(1).astype(float))
        tasks.append((pd.Series(row._asdict()), base + phase_cross_correlation(ref, red, upsample_factor=20)[0], t))
    with Pool() as p:
        rows = [x for r in p.imap(process_image, tasks) for x in r]
    m = pd.DataFrame(rows, columns=["date_utc", "id", "roof_depth_m", "fill_pct"]).round(2)
    if old is not None:
        m = pd.concat([old, m]).sort_values(["date_utc", "id"])
    m.to_csv(output, index=False)
    m = m.merge(t[["id", "diameter_m", "height_m"]], on="id")
    m["weight"] = m.diameter_m ** 2 * m.height_m
    m["product"] = m.fill_pct * m.weight
    g = m.groupby("date_utc")[["product", "weight"]].sum()
    (g["product"] / g["weight"]).round(2).rename("fill_pct").to_csv(DATA / "site_total.csv")
    print(len(tasks), "new images;", len(g), "images in total")


if __name__ == "__main__":
    main()
