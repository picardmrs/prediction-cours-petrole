"""Step 3: download the official Cushing stock (EIA) and compare it with our measure. Needs EIA_API_KEY."""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"


def main():
    q = urllib.parse.urlencode({
        "api_key": os.environ["EIA_API_KEY"], "frequency": "weekly", "data[0]": "value",
        "facets[series][]": "W_EPC0_SAX_YCUOK_MBBL", "start": "2023-12-01", "length": 5000})
    with urllib.request.urlopen(f"https://api.eia.gov/v2/petroleum/stoc/wstk/data/?{q}", timeout=60) as r:
        e = pd.DataFrame(json.load(r)["response"]["data"])
    e = pd.DataFrame({"date": pd.to_datetime(e.period), "million_barrels": e.value.astype(float) / 1000}).sort_values("date")
    e.to_csv(DATA / "official_stock.csv", index=False)
    g = pd.read_csv(DATA / "site_total.csv")
    g["date"] = pd.to_datetime(g.date_utc.str[:10])
    g = g.groupby("date", as_index=False).fill_pct.mean()
    s = lambda d: d.values.astype("datetime64[s]").astype(float)
    g["stock"] = np.interp(s(g.date), s(e.date), e.million_barrels)
    print("days:", len(g), "; correlation:", round(g.fill_pct.corr(g.stock), 2))
    for year, z in g.groupby(g.date.dt.year):
        print(year, len(z), "days, correlation", round(z.fill_pct.corr(z.stock), 2))


if __name__ == "__main__":
    main()
