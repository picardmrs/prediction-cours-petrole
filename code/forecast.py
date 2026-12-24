"""Step 4: forecast the next official Cushing stock and keep a log, written before publication.

The rule was fixed on 2026-12-24, learned on 2024-2025 and tested on 2017-2023 (tests/extra_checks.py).
A forecast can change with a new image until the official number is out. After that it never changes.
"""
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
LOG = DATA / "forecasts.csv"
FIELDS = ["week", "computed_at", "last_official", "forecast_change", "forecast_stock", "actual_stock"]
CONSTANT, TREND_WEIGHT, SATELLITE_WEIGHT = -0.1474, 0.1445, 0.2009
SMOOTHING = 8  # days


def main():
    s = pd.read_csv(DATA / "official_stock.csv", parse_dates=["date"]).set_index("date").million_barrels
    m = pd.read_csv(DATA / "site_total.csv")
    m = m.groupby(pd.to_datetime(m.date_utc.str[:10])).fill_pct.mean()
    days = np.array([d.toordinal() for d in m.index])
    log = pd.read_csv(LOG, dtype={"week": str}) if LOG.exists() else pd.DataFrame(columns=FIELDS)
    log = log.set_index("week").astype({c: float for c in FIELDS[2:]})
    for week in log.index[log.actual_stock.isna()]:
        if pd.Timestamp(week) in s.index:
            log.loc[week, "actual_stock"] = s[pd.Timestamp(week)]

    target = s.index[-1] + pd.Timedelta(days=7)
    f = target.toordinal()

    def level(center):
        k = days <= f + 4
        w = np.exp(-0.5 * ((days[k] - center) / SMOOTHING) ** 2)
        return (w * m.values[k]).sum() / w.sum() if w.sum() > 0.3 else np.nan

    change = np.nan
    if ((days > f - 7) & (days <= f + 4)).any():
        change = CONSTANT + TREND_WEIGHT * (s.iloc[-1] - s.iloc[-2]) + SATELLITE_WEIGHT * (level(f) - level(f - 7))
    week = target.strftime("%Y-%m-%d")
    if np.isnan(change):
        print("no forecast for", week, ": no recent clear image")
    elif week not in log.index or abs(log.loc[week, "forecast_change"] - change) >= 0.005:
        log.loc[week] = [datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), s.iloc[-1],
                         round(change, 2), round(s.iloc[-1] + change, 2), np.nan]
    log.rename_axis("week").reset_index()[FIELDS].to_csv(LOG, index=False)
    print(log.tail(3).to_string())


if __name__ == "__main__":
    main()
