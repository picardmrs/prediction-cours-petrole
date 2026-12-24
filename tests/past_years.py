"""Test on 2017-2023 and link with the oil price, following results/rules.md. Needs EIA_API_KEY on the first run."""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent / "data"
SMOOTHING, BLOCK = 8, 8


def eia(route, series, freq):
    q = {"api_key": os.environ["EIA_API_KEY"], "frequency": freq, "data[0]": "value", "facets[series][]": series,
         "start": "2016-11-01", "length": 5000}
    with urllib.request.urlopen(f"https://api.eia.gov/v2/petroleum/{route}/data/?{urllib.parse.urlencode(q)}", timeout=60) as r:
        d = pd.DataFrame(json.load(r)["response"]["data"])
    return pd.Series(d.value.astype(float).values, pd.to_datetime(d.period)).sort_index()


def load(name, *a):
    f = D / name
    if not f.exists():
        eia(*a).rename("value").rename_axis("date").to_csv(f)
    return pd.read_csv(f, parse_dates=["date"]).set_index("date").value


stock = load("stock.csv", "stoc/wstk", "W_EPC0_SAX_YCUOK_MBBL", "weekly") / 1000
price = load("wti_price.csv", "pri/spt", "RWTC", "daily")
m = pd.concat([pd.read_csv(D / "site_total_2017_2023.csv"), pd.read_csv(D.parent.parent / "data/site_total.csv")])
m["day"] = pd.to_datetime(m.date_utc.str[:10])
sat = m.groupby("day").fill_pct.mean()
days = np.array([d.toordinal() for d in sat.index])
rng = np.random.default_rng(0)


def level(center, limit):
    k = days <= limit
    w = np.exp(-0.5 * ((days[k] - center) / SMOOTHING) ** 2)
    return (w * sat.values[k]).sum() / w.sum() if w.sum() > 0.3 else np.nan


def draw(n, times=5000):
    d = rng.integers(0, max(1, n - BLOCK + 1), (times, int(np.ceil(n / BLOCK))))
    return (d[..., None] + np.arange(BLOCK)).reshape(times, -1)[:, :n].clip(0, n - 1)


rows = []
for v0, v in zip(stock.index[:-1], stock.index[1:]):
    f = v.toordinal()
    if ((days <= f + 4) & (days > f - 7)).any():
        rows.append((v, stock[v], stock[v] - stock[v0], level(f, f + 4), level(f, f + 4) - level(v0.toordinal(), f + 4)))
z = pd.DataFrame(rows, columns=["date", "stock", "actual", "level", "sat"]).dropna().set_index("date")
a = z[(z.index.year >= 2024) & (z.index.year <= 2025)]
slope, base = np.polyfit(a.sat, a.actual, 1)
z["gain"] = z.actual.abs() - (base + slope * z.sat - z.actual).abs()
b = z[z.index.year <= 2023]
g = b.gain.values[draw(len(b))].mean(1)
print(f"rule: base {base:.3f}, slope {slope:.3f}")
print(f"2017-2023, {len(b)} weeks: error {(b.actual.abs() - b.gain).mean():.3f}, baseline {b.actual.abs().mean():.3f}, "
      f"gain {b.gain.mean():.3f} (95%: {np.percentile(g, 2.5):.3f} to {np.percentile(g, 97.5):.3f})")
c = np.array([np.corrcoef(b.sat.values[i], b.actual.values[i])[0, 1] for i in draw(len(b), 2000)])
print(f"correlation of changes {b.sat.corr(b.actual):.2f} (95%: {np.percentile(c, 2.5):.2f} to {np.percentile(c, 97.5):.2f}); of levels {b.level.corr(b.stock):.2f}")
print(z.groupby(z.index.year).apply(lambda q: pd.Series({"weeks": len(q), "r_level": q.level.corr(q.stock), "r_changes": q.sat.corr(q.actual),
      "error": (q.actual.abs() - q.gain).mean(), "baseline": q.actual.abs().mean()})).round(2).to_string())
z.round(3).to_csv(D / "weeks.csv")

print("\nWTI price")
p = price[price > 0].resample("D").ffill()  # the negative price of 20 April 2020 has no logarithm
R = []
for v in pd.date_range("2017-01-06", sat.index[-1], freq="7D"):
    f = v.toordinal()
    if ((days <= f - 1) & (days > f - 8)).any() and v in p.index:
        s = {k: level(f, f - 1) - level(f - 7 * k, f - 1) for k in (1, 4)}
        r = {h: 100 * np.log(p.get(v + pd.Timedelta(weeks=h), np.nan) / p[v]) for h in (1, 2, 4)}
        R.append({"date": v, **{f"s{k}": x for k, x in s.items()}, **{f"r{h}": x for h, x in r.items()}})
R = pd.DataFrame(R).set_index("date")
R.round(3).to_csv(D / "price_weeks.csv")
for k in (1, 4):
    for h in (1, 2, 4):
        q = R[[f"s{k}", f"r{h}"]].dropna()
        x, y = q.values.T
        t = np.array([np.corrcoef(x[i], y[i])[0, 1] for i in draw(len(q), 4000)])
        val = min(1, 2 * min((t >= 0).mean(), (t <= 0).mean()))
        halves = [round(float(np.corrcoef(*q[mask].values.T)[0, 1]), 2) for mask in (q.index.year <= 2021, q.index.year > 2021)]
        print(f"{k}-week change -> price {h} week(s) later: n={len(q)} r={np.corrcoef(x, y)[0, 1]:.2f} "
              f"(95%: {np.percentile(t, 2.5):.2f} to {np.percentile(t, 97.5):.2f}) p={val:.3f} before/after 2022 {halves}")
