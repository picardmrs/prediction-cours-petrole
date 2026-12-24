"""Used once for the 2017-2023 test: remove the 1000 offset left in two images and drop hazy ones.

Usage: python fix_2022_images.py FOLDER   (a folder with image_index.csv and images/)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

folder = Path(sys.argv[1])
index = pd.read_csv(folder / "image_index.csv")
for i, row in index[index.status == "clear"].iterrows():
    file = folder / row.file
    with rasterio.open(file) as s:
        img, profile = s.read(), s.profile
    if np.median(img[3]) > 5000:
        index.loc[i, "status"] = "hazy"
        print("dropped", row.file)
    elif row.date_utc[:10] >= "2022-01-25" and str(row.offset_applied) == "False":
        img = np.where(img > 0, np.clip(img.astype(int) - 1000, 1, None), 0).astype(img.dtype)
        with rasterio.open(file, "w", **profile) as w:
            w.write(img)
        index.loc[i, "offset_applied"] = True
        print("offset removed", row.file)
index.to_csv(folder / "image_index.csv", index=False)
