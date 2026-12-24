"""Prévoit le prochain stock officiel de Cushing et tient un journal, écrit avant la publication.

Règle figée le 24/12/2026, apprise sur 2024-2025 et testée sur 2017-2023 (controle/verifier.py).
Une prévision peut changer avec une nouvelle image jusqu'à la publication, puis elle ne bouge plus.
"""
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent.parent / "donnees"
JOURNAL = D / "previsions.csv"
CHAMPS = ["semaine", "calcule_le", "dernier_officiel", "variation_prevue", "stock_prevu", "stock_reel"]
CONSTANTE, POIDS_TENDANCE, POIDS_SATELLITE = -0.1474, 0.1445, 0.2009
LISSAGE = 8  # jours


def main():
    s = pd.read_csv(D / "stock_officiel.csv", parse_dates=["date"]).set_index("date").stock_mbarils
    m = pd.read_csv(D / "total_site.csv")
    m = m.groupby(pd.to_datetime(m.date_utc.str[:10])).remplissage_pct.mean()
    j = np.array([d.toordinal() for d in m.index])
    J = pd.read_csv(JOURNAL, dtype={"semaine": str}) if JOURNAL.exists() else pd.DataFrame(columns=CHAMPS)
    J = J.set_index("semaine").astype({c: float for c in CHAMPS[2:]})
    for semaine in J.index[J.stock_reel.isna()]:
        if pd.Timestamp(semaine) in s.index:
            J.loc[semaine, "stock_reel"] = s[pd.Timestamp(semaine)]

    dernier = s.index[-1]
    cible = dernier + pd.Timedelta(days=7)
    f = cible.toordinal()

    def niveau(centre):
        k = j <= f + 4
        p = np.exp(-0.5 * ((j[k] - centre) / LISSAGE) ** 2)
        return (p * m.values[k]).sum() / p.sum() if p.sum() > 0.3 else np.nan

    v = np.nan
    if ((j > f - 7) & (j <= f + 4)).any():
        v = CONSTANTE + POIDS_TENDANCE * (s.iloc[-1] - s.iloc[-2]) + POIDS_SATELLITE * (niveau(f) - niveau(f - 7))
    cle = cible.strftime("%Y-%m-%d")
    if np.isnan(v):
        print("pas de prévision pour le", cle, ": aucune image claire récente")
    elif cle not in J.index or abs(J.loc[cle, "variation_prevue"] - v) >= 0.005:
        J.loc[cle] = [datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), s.iloc[-1], round(v, 2), round(s.iloc[-1] + v, 2), np.nan]
    J.rename_axis("semaine").reset_index()[CHAMPS].to_csv(JOURNAL, index=False)
    print(J.tail(3).to_string())


if __name__ == "__main__":
    main()
