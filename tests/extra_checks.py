"""Extra checks added after seeing the first result (exploratory, not in the rules)."""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent / "data"
load = lambda n: pd.read_csv(D / n, parse_dates=["date"]).set_index("date")
z, s, p = load("weeks.csv"), load("stock.csv").value / 1000, load("wti_price.csv").value
z["before"] = s.diff().shift(1).reindex(z.index)
z = z.dropna()
a, b = z[z.index.year.isin([2024, 2025])], z[z.index.year <= 2023]
rng = np.random.default_rng(0)


def draw(n, times=5000, block=8):
    d = rng.integers(0, n - block + 1, (times, n // block + 1))
    return (d[..., None] + np.arange(block)).reshape(times, -1)[:, :n]


def error(cols):
    X = lambda q: np.column_stack([np.ones(len(q))] + [q[c] for c in cols])
    return (X(b) @ np.linalg.lstsq(X(a), a.actual, rcond=None)[0] - b.actual).abs().values


e = {"last number": b.actual.abs().values, "trend": error(["before"]), "satellite": error(["sat"]), "trend + satellite": error(["before", "sat"])}
for k, v in e.items():
    print(f"{k:18s} error {v.mean():.3f}")
for x, y in (("trend", "satellite"), ("trend", "trend + satellite")):
    g = e[x] - e[y]
    m = g[draw(len(g))].mean(1)
    print(f"{y} vs {x}: gain {g.mean():.3f} (95%: {np.percentile(m, 2.5):.3f} to {np.percentile(m, 97.5):.3f})")
print("right direction (up or down):", round((np.sign(b.sat) == np.sign(b.actual)).mean(), 3), "; trend:", round((np.sign(b.before) == np.sign(b.actual)).mean(), 3))
print("placebo, satellite shifted by 26 weeks:", round(b.sat.shift(26).corr(b.actual), 2))

p = p[p > 0].resample("D").ffill()
print("\nReal EIA number known the day before publication, price from Tuesday to:")
v = s.diff().loc["2017":]
for name, h in (("Wednesday", 1), ("next Tuesday", 7), ("4 weeks later", 28)):
    t = v.index + pd.Timedelta(days=4)
    r = pd.Series(100 * np.log(p.reindex(t + pd.Timedelta(days=h)).values / p.reindex(t).values), v.index)
    q = pd.concat([v, r], axis=1).dropna().values
    c = np.array([np.corrcoef(q[i].T)[0, 1] for i in draw(len(q), 3000)])
    print(f"{name:14s} n={len(q)} r={np.corrcoef(q.T)[0, 1]:.2f} (95%: {np.percentile(c, 2.5):.2f} to {np.percentile(c, 97.5):.2f})")
