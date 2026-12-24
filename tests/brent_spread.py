"""Link between the satellite measure and the WTI/Brent spread, following results/rules_brent.md."""
import contextlib
import io

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    from past_years import days, level, load, price, sat, stock

BLOCK, THRESHOLD = 8, 0.05 / 12
rng = np.random.default_rng(1)
brent = load("brent_price.csv", "pri/spt", "RBRTE", "daily")
daily = lambda p: p[p > 0].resample("D").ffill()
spread = (100 * np.log(daily(price) / daily(brent))).dropna()


def check(x, y, times=20000):
    n = len(x)
    d = rng.integers(0, n - BLOCK + 1, (times, n // BLOCK + 1))
    i = (d[..., None] + np.arange(BLOCK)).reshape(times, -1)[:, :n]
    a, b = x[i], y[i]
    a, b = a - a.mean(1, keepdims=True), b - b.mean(1, keepdims=True)
    t = (a * b).sum(1) / np.sqrt((a**2).sum(1) * (b**2).sum(1))
    return np.corrcoef(x, y)[0, 1], np.percentile(t, 2.5), np.percentile(t, 97.5), min(1, 2 * min((t >= 0).mean(), (t <= 0).mean()))


rows = []
for v in pd.date_range("2017-01-06", sat.index[-1], freq="7D"):
    f = v.toordinal()
    if ((days <= f - 1) & (days > f - 8)).any() and v in spread.index:
        rows.append({"date": v, **{f"s{k}": level(f, f - 1) - level(f - 7 * k, f - 1) for k in (1, 4)},
                     **{f"e{h}": spread.get(v + pd.Timedelta(weeks=h), np.nan) - spread[v] for h in (1, 2, 4)}})
R = pd.DataFrame(rows).set_index("date")
covid = (R.index >= "2020-03-01") & (R.index < "2020-06-01")
print(f"last common price {spread.index[-1].date()}; average spread {spread['2017':].mean():.1f}%")
for k in (1, 4):
    for h in (1, 2, 4):
        q = lambda m: R.loc[m, [f"s{k}", f"e{h}"]].dropna()
        trial, control = q(R.index.year <= 2022), q(R.index.year >= 2023)
        a, c = check(*trial.values.T), check(*control.values.T)
        ok = a[3] < THRESHOLD and a[0] < 0 and c[0] < 0 and c[3] < 0.05
        s = q((R.index.year <= 2022) & ~covid)
        print(f"{k}-week change -> spread {h} week(s) later: trial n={len(trial)} r={a[0]:.2f} ({a[1]:.2f} to {a[2]:.2f}) p={a[3]:.4f} | "
              f"control n={len(control)} r={c[0]:.2f} ({c[1]:.2f} to {c[2]:.2f}) p={c[3]:.4f} | "
              f"without covid r={s.corr().iloc[0, 1]:.2f}, ranks {trial.corr('spearman').iloc[0, 1]:.2f} / {control.corr('spearman').iloc[0, 1]:.2f} | {'LINK' if ok else 'no link'}")
print("\nFor comparison: real EIA number known the day before")
v = stock.diff().loc["2017":]
t = v.index + pd.Timedelta(days=4)
for name, h in (("Wednesday", 1), ("1 week", 7), ("2 weeks", 14), ("4 weeks", 28)):
    q = pd.concat([v, pd.Series(spread.reindex(t + pd.Timedelta(days=h)).values - spread.reindex(t).values, v.index)], axis=1).dropna()
    for part, m in (("trial", q.index.year <= 2022), ("control", q.index.year >= 2023)):
        r = check(*q[m].values.T)
        print(f"{name:10s}{part:8s} n={m.sum()} r={r[0]:.2f} ({r[1]:.2f} to {r[2]:.2f}) p={r[3]:.4f}")
