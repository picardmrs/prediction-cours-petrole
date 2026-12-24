# WTI/Brent spread: rules written before seeing the results (2026-12-23T23:10:35Z)

*Translated from French.*

- Same satellite measure. EIA spot prices: WTI (RWTC) and Brent (RBRTE).
- Spread = 100 x log(WTI / Brent), in %. Start: Friday price, using only images taken up to Thursday.
- Hypothesis: if the Cushing stock rises, US oil falls compared with Brent. So we expect a negative correlation.
- 6 tests: change in the measure over 1 and 4 weeks, against the change in the spread 1, 2 and 4 weeks later.
- Trial period: 2017-2022. Control period: 2023-2026, looked at only once.
- Count: 6 price tests already done + 6 here = 12. Threshold: p < 0.05 / 12 = 0.0042 (two-sided, drawn in blocks of 8 weeks).
- A link is kept only if, for the same test: p is below the threshold in the trial period with a negative sign, and the control period has a negative sign with p < 0.05.
- Robustness, which cannot create a result: same calculation without March to May 2020 (negative WTI price in April 2020), and with ranks.
- For comparison, not counted: same calculation with the real EIA number known the day before publication, Tuesday price.
