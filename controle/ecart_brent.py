"""Lien entre la mesure satellite et l'écart WTI/Brent, selon protocole_ecart.md. Demande EIA_API_KEY au premier lancement."""
import contextlib
import io
from pathlib import Path

import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()):
    from analyser import charger, jours, niveau, sat, stock, prix

BLOC, SEUIL = 8, 0.05 / 12
rng = np.random.default_rng(1)
brent = charger("prix_brent.csv", "pri/spt", "RBRTE", "daily")
quotidien = lambda p: p[p > 0].resample("D").ffill()
ecart = (100 * np.log(quotidien(prix) / quotidien(brent))).dropna()


def tester(x, y, nb=20000):
    n = len(x)
    d = rng.integers(0, n - BLOC + 1, (nb, n // BLOC + 1))
    i = (d[..., None] + np.arange(BLOC)).reshape(nb, -1)[:, :n]
    a, b = x[i], y[i]
    a, b = a - a.mean(1, keepdims=True), b - b.mean(1, keepdims=True)
    t = (a * b).sum(1) / np.sqrt((a**2).sum(1) * (b**2).sum(1))
    return np.corrcoef(x, y)[0, 1], np.percentile(t, 2.5), np.percentile(t, 97.5), min(1, 2 * min((t >= 0).mean(), (t <= 0).mean()))


L = []
for v in pd.date_range("2017-01-06", sat.index[-1], freq="7D"):
    f = v.toordinal()
    if ((jours <= f - 1) & (jours > f - 8)).any() and v in ecart.index:
        L.append({"date": v, **{f"s{k}": niveau(f, f - 1) - niveau(f - 7 * k, f - 1) for k in (1, 4)},
                  **{f"e{h}": ecart.get(v + pd.Timedelta(weeks=h), np.nan) - ecart[v] for h in (1, 2, 4)}})
R = pd.DataFrame(L).set_index("date")
covid = (R.index >= "2020-03-01") & (R.index < "2020-06-01")
print(f"dernier prix commun {ecart.index[-1].date()} ; écart moyen {ecart['2017':].mean():.1f} %")
for k in (1, 4):
    for h in (1, 2, 4):
        q = lambda m: R.loc[m, [f"s{k}", f"e{h}"]].dropna()
        essai, controle = q(R.index.year <= 2022), q(R.index.year >= 2023)
        a, c = tester(*essai.values.T), tester(*controle.values.T)
        ok = a[3] < SEUIL and a[0] < 0 and c[0] < 0 and c[3] < 0.05
        s = q((R.index.year <= 2022) & ~covid)
        print(f"{k} sem. -> écart {h} sem. après : essai n={len(essai)} r={a[0]:.2f} ({a[1]:.2f} à {a[2]:.2f}) p={a[3]:.4f} | "
              f"contrôle n={len(controle)} r={c[0]:.2f} ({c[1]:.2f} à {c[2]:.2f}) p={c[3]:.4f} | "
              f"sans covid r={s.corr().iloc[0, 1]:.2f}, rangs {essai.corr('spearman').iloc[0, 1]:.2f} / {controle.corr('spearman').iloc[0, 1]:.2f} | {'RETENU' if ok else 'non retenu'}")
print("\nRéférence : vrai chiffre EIA connu la veille")
v = stock.diff().loc["2017":]
t = v.index + pd.Timedelta(days=4)
for nom, h in (("mercredi", 1), ("1 sem.", 7), ("2 sem.", 14), ("4 sem.", 28)):
    q = pd.concat([v, pd.Series(ecart.reindex(t + pd.Timedelta(days=h)).values - ecart.reindex(t).values, v.index)], axis=1).dropna()
    for p, m in (("essai", q.index.year <= 2022), ("contrôle", q.index.year >= 2023)):
        r = tester(*q[m].values.T)
        print(f"{nom:9s}{p:9s} n={m.sum()} r={r[0]:.2f} ({r[1]:.2f} à {r[2]:.2f}) p={r[3]:.4f}")
