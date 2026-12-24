"""Vérifications ajoutées après le résultat (exploratoires, hors protocole)."""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent / "donnees"
lire = lambda n: pd.read_csv(D / n, parse_dates=["date"]).set_index("date")
z, s, p = lire("semaines.csv"), lire("stock.csv").valeur / 1000, lire("prix_wti.csv").valeur
z["avant"] = s.diff().shift(1).reindex(z.index)
z = z.dropna()
a, b = z[z.index.year.isin([2024, 2025])], z[z.index.year <= 2023]
rng = np.random.default_rng(0)


def tirer(n, nb=5000, bloc=8):
    d = rng.integers(0, n - bloc + 1, (nb, n // bloc + 1))
    return (d[..., None] + np.arange(bloc)).reshape(nb, -1)[:, :n]


def erreur(cols):
    X = lambda q: np.column_stack([np.ones(len(q))] + [q[c] for c in cols])
    return (X(b) @ np.linalg.lstsq(X(a), a.vrai, rcond=None)[0] - b.vrai).abs().values


e = {"report": b.vrai.abs().values, "tendance": erreur(["avant"]), "satellite": erreur(["sat"]), "tendance + satellite": erreur(["avant", "sat"])}
for k, v in e.items():
    print(f"{k:22s} erreur {v.mean():.3f}")
for x, y in (("tendance", "satellite"), ("tendance", "tendance + satellite")):
    g = e[x] - e[y]
    m = g[tirer(len(g))].mean(1)
    print(f"{y} contre {x} : gain {g.mean():.3f} (95 % : {np.percentile(m, 2.5):.3f} à {np.percentile(m, 97.5):.3f})")
print("bon sens (hausse ou baisse) :", round((np.sign(b.sat) == np.sign(b.vrai)).mean(), 3), "; tendance :", round((np.sign(b.avant) == np.sign(b.vrai)).mean(), 3))
print("placebo, satellite décalé de 26 semaines :", round(b.sat.shift(26).corr(b.vrai), 2))

p = p[p > 0].resample("D").ffill()
print("\nVrai chiffre EIA connu la veille de sa publication, prix du mardi à :")
v = s.diff().loc["2017":]
for nom, h in (("mercredi", 1), ("mardi suivant", 7), ("4 semaines après", 28)):
    t = v.index + pd.Timedelta(days=4)
    r = pd.Series(100 * np.log(p.reindex(t + pd.Timedelta(days=h)).values / p.reindex(t).values), v.index)
    q = pd.concat([v, r], axis=1).dropna().values
    c = np.array([np.corrcoef(q[i].T)[0, 1] for i in tirer(len(q), 3000)])
    print(f"{nom:18s} n={len(q)} r={np.corrcoef(q.T)[0, 1]:.2f} (95 % : {np.percentile(c, 2.5):.2f} à {np.percentile(c, 97.5):.2f})")
