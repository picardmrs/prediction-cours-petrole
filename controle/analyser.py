"""Contrôle sur 2017-2023 et lien avec le prix, selon resultats/protocole.md. Demande EIA_API_KEY au premier lancement."""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent / "donnees"
LISSAGE, BLOC = 8, 8


def eia(route, serie, freq):
    q = {"api_key": os.environ["EIA_API_KEY"], "frequency": freq, "data[0]": "value", "facets[series][]": serie,
         "start": "2016-11-01", "length": 5000}
    with urllib.request.urlopen(f"https://api.eia.gov/v2/petroleum/{route}/data/?{urllib.parse.urlencode(q)}", timeout=60) as r:
        d = pd.DataFrame(json.load(r)["response"]["data"])
    return pd.Series(d.value.astype(float).values, pd.to_datetime(d.period)).sort_index()


def charger(nom, *a):
    f = D / nom
    if not f.exists():
        eia(*a).rename("valeur").rename_axis("date").to_csv(f)
    return pd.read_csv(f, parse_dates=["date"]).set_index("date").valeur


stock = charger("stock.csv", "stoc/wstk", "W_EPC0_SAX_YCUOK_MBBL", "weekly") / 1000
prix = charger("prix_wti.csv", "pri/spt", "RWTC", "daily")
m = pd.concat([pd.read_csv(D / "total_2017_2023.csv"), pd.read_csv(D.parent.parent / "donnees/total_site.csv")])
m["jour"] = pd.to_datetime(m.date_utc.str[:10])
sat = m.groupby("jour").remplissage_pct.mean()
jours = np.array([d.toordinal() for d in sat.index])
rng = np.random.default_rng(0)


def niveau(centre, limite):
    k = jours <= limite
    p = np.exp(-0.5 * ((jours[k] - centre) / LISSAGE) ** 2)
    return (p * sat.values[k]).sum() / p.sum() if p.sum() > 0.3 else np.nan


def tirer(n, nb=5000):
    d = rng.integers(0, max(1, n - BLOC + 1), (nb, int(np.ceil(n / BLOC))))
    return (d[..., None] + np.arange(BLOC)).reshape(nb, -1)[:, :n].clip(0, n - 1)


L = []
for v0, v in zip(stock.index[:-1], stock.index[1:]):
    f = v.toordinal()
    if ((jours <= f + 4) & (jours > f - 7)).any():
        L.append((v, stock[v], stock[v] - stock[v0], niveau(f, f + 4), niveau(f, f + 4) - niveau(v0.toordinal(), f + 4)))
z = pd.DataFrame(L, columns=["date", "stock", "vrai", "niveau", "sat"]).dropna().set_index("date")
a = z[(z.index.year >= 2024) & (z.index.year <= 2025)]
pente, base = np.polyfit(a.sat, a.vrai, 1)
z["gain"] = z.vrai.abs() - (base + pente * z.sat - z.vrai).abs()
b = z[z.index.year <= 2023]
g = b.gain.values[tirer(len(b))].mean(1)
print(f"règle : base {base:.3f}, pente {pente:.3f}")
print(f"2017-2023, {len(b)} semaines : erreur {(b.vrai.abs() - b.gain).mean():.3f}, référence {b.vrai.abs().mean():.3f}, "
      f"gain {b.gain.mean():.3f} (95 % : {np.percentile(g, 2.5):.3f} à {np.percentile(g, 97.5):.3f})")
c = np.array([np.corrcoef(b.sat.values[i], b.vrai.values[i])[0, 1] for i in tirer(len(b), 2000)])
print(f"corrélation des variations {b.sat.corr(b.vrai):.2f} (95 % : {np.percentile(c, 2.5):.2f} à {np.percentile(c, 97.5):.2f}) ; du niveau {b.niveau.corr(b.stock):.2f}")
print(z.groupby(z.index.year).apply(lambda q: pd.Series({"semaines": len(q), "r_niveau": q.niveau.corr(q.stock), "r_variations": q.sat.corr(q.vrai),
      "erreur": (q.vrai.abs() - q.gain).mean(), "reference": q.vrai.abs().mean()})).round(2).to_string())
z.round(3).to_csv(D / "semaines.csv")

print("\nPrix WTI")
p = prix[prix > 0].resample("D").ffill()  # le prix négatif du 20 avril 2020 n'a pas de logarithme
R = []
for v in pd.date_range("2017-01-06", sat.index[-1], freq="7D"):
    f = v.toordinal()
    if ((jours <= f - 1) & (jours > f - 8)).any() and v in p.index:
        s = {k: niveau(f, f - 1) - niveau(f - 7 * k, f - 1) for k in (1, 4)}
        r = {h: 100 * np.log(p.get(v + pd.Timedelta(weeks=h), np.nan) / p[v]) for h in (1, 2, 4)}
        R.append({"date": v, **{f"s{k}": x for k, x in s.items()}, **{f"r{h}": x for h, x in r.items()}})
R = pd.DataFrame(R).set_index("date")
R.round(3).to_csv(D / "prix_semaines.csv")
for k in (1, 4):
    for h in (1, 2, 4):
        q = R[[f"s{k}", f"r{h}"]].dropna()
        x, y = q.values.T
        t = np.array([np.corrcoef(x[i], y[i])[0, 1] for i in tirer(len(q), 4000)])
        obs = np.corrcoef(x, y)[0, 1]
        val = min(1, 2 * min((t >= 0).mean(), (t <= 0).mean()))
        moitie = [round(np.corrcoef(*q[mask].values.T)[0, 1], 2) for mask in (q.index.year <= 2021, q.index.year > 2021)]
        print(f"variation sur {k} sem. -> prix {h} sem. après : n={len(q)} r={obs:.2f} (95 % : {np.percentile(t, 2.5):.2f} à {np.percentile(t, 97.5):.2f}) p={val:.3f} avant/après 2022 {moitie}")
