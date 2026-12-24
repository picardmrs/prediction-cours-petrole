# Test on past years: rules written before seeing the results

*Translated from French. The program names were changed later; the calculation is the same.*

- Fixed on 2026-12-23T22:57:56Z. Original SHA-256 (first 16 characters): measuring program 7d7e1e6f25810536; tank list 64fcc4d19fd31ed7.
- Years judged: all available years from 2017 to 2023. None was used to choose the settings.
- Measure: same tanks, same settings, same 8-day smoothing, images taken before the Wednesday publication.
- Forecast rule: slope and base learned on 2024-2025, with no new tuning.
- Main criterion: average error compared with repeating the last official number, with a 95% interval (drawn in blocks of 8 weeks). The advantage is proven only if the whole interval is above zero.
- Secondary criteria: correlation of levels and of changes, by year.
- Price (WTI, EIA spot price): change in the log price 1, 2 and 4 weeks after a known image. Signal tested: change in our measure over one week and over four weeks. Hypothesis: a rising stock comes before a falling price. 6 tests in total, corrected threshold 0.05 / 6. No buy or sell order.
- Known limit: the tank list comes from photos of 2019 and 2025. Tanks built or removed before may distort the first years.

## Added on 2026-12-23T23:06:50Z, before any comparison with the stock or the price

Check of the images only, same rule for every year:

- Images of 8 and 18 February 2022: the provider left an offset of 1000 in all 4 colors (taken after 25 January 2022, marked "not corrected"). We remove it.
- Hazy images missed by the cloud filter: we drop any image with a median near-infrared brightness above 5000 (known case: 20 December 2022).
- The result without these fixes is also reported: gain 0.099 (95%: 0.019 to 0.170), same conclusion.
