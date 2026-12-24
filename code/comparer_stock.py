"""Étape 5 : compare notre mesure au stock officiel de Cushing (EIA). Demande la variable EIA_API_KEY."""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

DOSSIER = Path(__file__).resolve().parent.parent / "donnees"


def main():
    q = urllib.parse.urlencode({
        "api_key": os.environ["EIA_API_KEY"], "frequency": "weekly", "data[0]": "value",
        "facets[series][]": "W_EPC0_SAX_YCUOK_MBBL", "start": "2023-12-01", "length": 5000})
    with urllib.request.urlopen(f"https://api.eia.gov/v2/petroleum/stoc/wstk/data/?{q}", timeout=60) as r:
        e = pd.DataFrame(json.load(r)["response"]["data"])
    e = pd.DataFrame({"date": pd.to_datetime(e.period), "stock_mbarils": e.value.astype(float) / 1000}).sort_values("date")
    e.to_csv(DOSSIER / "stock_officiel.csv", index=False)
    g = pd.read_csv(DOSSIER / "total_site.csv")
    g["date"] = pd.to_datetime(g.date_utc.str[:10])
    g = g.groupby("date", as_index=False).remplissage_pct.mean()
    s = lambda d: d.values.astype("datetime64[s]").astype(float)
    g["stock_mbarils"] = np.interp(s(g.date), s(e.date), e.stock_mbarils)
    print("jours :", len(g), "; corrélation :", round(g.remplissage_pct.corr(g.stock_mbarils), 2))
    for an, z in g.groupby(g.date.dt.year):
        print(an, len(z), "jours, corrélation", round(z.remplissage_pct.corr(z.stock_mbarils), 2))
    avant, apres = g[g.date.dt.year < 2026], g[g.date.dt.year == 2026]
    droite = np.polyfit(avant.remplissage_pct, avant.stock_mbarils, 1)
    err = np.abs(np.polyval(droite, apres.remplissage_pct) - apres.stock_mbarils).mean()
    print("2026, réglé sur 2024-2025 : erreur moyenne", round(err, 2), "M barils")


if __name__ == "__main__":
    main()
