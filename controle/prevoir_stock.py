"""Contrôle de l'avantage : le satellite prévoit-il le prochain stock officiel mieux que le dernier chiffre publié ?

Pour chaque vendredi, on ne garde que les images prises avant la publication (mercredi).
La règle est apprise sur 2024-2025, puis jugée sur 2026.
"""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent.parent / "donnees"
LISSAGE = 8  # jours

m = pd.read_csv(D / "total_site.csv")
m["jour"] = pd.to_datetime(m.date_utc.str[:10])
sat = m.groupby("jour").remplissage_pct.mean()
stock = pd.read_csv(D / "stock_officiel.csv", parse_dates=["date"]).set_index("date").stock_mbarils
jours = np.array([d.toordinal() for d in sat.index])


def niveau(vendredi, limite):
    k = jours <= limite
    p = np.exp(-0.5 * ((jours[k] - vendredi) / LISSAGE) ** 2)
    return (p * sat.values[k]).sum() / p.sum() if p.sum() > 0.3 else np.nan


lignes = []
for avant, v in zip(stock.index[:-1], stock.index[1:]):
    f = v.toordinal()
    if ((jours <= f + 4) & (jours > f - 7)).any():
        lignes.append((v, stock[v] - stock[avant], niveau(f, f + 4) - niveau(avant.toordinal(), f + 4)))
z = pd.DataFrame(lignes, columns=["date", "vrai", "satellite"]).dropna().set_index("date")
a, b = z[z.index.year < 2026], z[z.index.year == 2026]
pente, base = np.polyfit(a.satellite, a.vrai, 1)
erreur, reference = (base + pente * b.satellite - b.vrai).abs(), b.vrai.abs()
gain = (reference - erreur).values
tirages = np.random.default_rng(0).integers(0, len(gain), (5000, len(gain)))
print(f"2026, {len(b)} semaines : erreur {erreur.mean():.2f}, référence {reference.mean():.2f} M barils ; "
      f"gain entre {np.percentile(gain[tirages].mean(1), 2.5):.2f} et {np.percentile(gain[tirages].mean(1), 97.5):.2f} (95 %) ; "
      f"corrélation des variations {b.satellite.corr(b.vrai):.2f}")
