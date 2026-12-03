# Week 6 Project 2 — View Reconciliations & Spot Checks (V3)

## 1. Full-Table & View Reconciliations
| Check | View / Metric | Expected / Reference | Observed Value | Status |
| --- | --- | --- | --- | --- |
| Total rows | `v_monthly_summary.record_count` vs `SELECT count(*) FROM records` | `85684` | `85684` | Pass |
| Costed rows | `v_monthly_summary.costed_record_count` vs `epd` rows | `63839` | `63839` | Pass |
| Total cost (DB) | `v_monthly_summary.total_actual_cost` vs `SELECT sum(actual_cost) FROM records` | `3821278.42` | `3821278.42` | Pass |
| Median cost | `v_monthly_summary.median_actual_cost` vs `percentile_cont(0.5)` | `13.18` | `13.18` | Pass |
| Top segments cost sum | `SELECT sum(total_cost) FROM v_top_segments` vs `records` | `3821278.42` | `3821278.42` | Pass |
| Top segments row sum | `SELECT sum(record_count) FROM v_top_segments` vs `records` | `85684` | `85684` | Pass |
| Source counts sum | `63839 (epd) + 15717 (epraccur) + 6128 (registrations)` | `85684` | `85684` | Pass |

## 2. Independent `pandas` Cross-Check & Rounding Audit (Outside SQL Views)
Computed directly from `week5\data\out\loaded.csv` using `pandas`:
- **Total CSV rows:** `85684` (`epd`: `63839`, `epraccur`: `15717`, `registrations`: `6128`) — matches `records` (`85684`) and `v_quality_by_source` per-source counts.
- **EPD median `actual_cost`:** `13.18` — matches `v_monthly_summary.median_actual_cost` (`13.18`).
- **EPD cost rounding audit (`28.55` total delta):**
  - Unrounded `pandas` EPD `actual_cost` sum: `3821306.97`.
  - Per-row rounded `epd['actual_cost_num'].round(2).sum()` in `pandas`: `3821278.44` (accounts for `28.53` of the `28.55` difference).
  - PostgreSQL `records` `sum(actual_cost)` (`numeric(12,2)`): `3821278.42` (`0.02` residual vs. `pandas` `.round(2).sum()` due to float/half-to-even rounding across `63,839` rows).
- **Practice `J82155` breakdown by source (`records` `GROUP BY source`):**
  - `epd`: `207` rows, `sum_cost = 43780.79`
  - `epraccur`: `1` row, `sum_cost = 0.00`
  - `registrations`: `1` row, `sum_cost = 0.00`
  - Total across all sources: `209` rows, `43780.79` cost.

## 3. All 9 Spot Checks (Explicit Values Recorded)
| # | View | Target / Segment | Metric Checked | View Value | Cross-Check Value | Match |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `v_monthly_summary` | `load_month = 2026-12-01` | `record_count` | `85684` | `85684` (`SELECT count(*) FROM records` & `pandas` total) | Yes |
| 2 | `v_monthly_summary` | `load_month = 2026-12-01` | `total_actual_cost` | `3821278.42` | `3821278.42` (`SELECT sum(actual_cost) FROM records`; `3821278.44` via `pandas` `.round(2).sum()`) | Yes |
| 3 | `v_monthly_summary` | `load_month = 2026-12-01` | `median_actual_cost` | `13.18` | `13.18` (`pandas` `epd` median & SQL `percentile_cont`) | Yes |
| 4 | `v_top_segments` | Rank 1 (`J82155`, `PORTSDOWN GROUP PRACTICE`) | `total_cost` & `record_count` | `43780.79` / `209` | `43780.79` / `209` (`GROUP BY`: `207` `epd`, `1` `epraccur`, `1` `registrations`) | Yes |
| 5 | `v_top_segments` | Rank 2 (`Y08714`, `THAMES VALLEY APPLIANCE SERVICE`) | `total_cost` & `record_count` | `41322.66` / `131` | `41322.66` / `131` (`GROUP BY practice_code` on `records`) | Yes |
| 6 | `v_top_segments` | Rank 3 (`Y08792`, `NHS SURREY ICB - APPLIANCE SERVICE`) | `total_cost` & `record_count` | `29654.22` / `94` | `29654.22` / `94` (`GROUP BY practice_code` on `records`) | Yes |
| 7 | `v_top_segments` | Mid-rank (`L81067`, `SOUTHMEAD & HENBURY FAMILY PRACTICE`) | `total_cost` & `record_count` | `0.00` / `1` | `0.00` / `1` (`GROUP BY practice_code` on `records`) | Yes |
| 8 | `v_top_segments` | Lowest rank (`Y09295`, `MORRELL PHARMACY`) | `total_cost` & `record_count` | `0.00` / `1` | `0.00` / `1` (`GROUP BY practice_code` on `records`) | Yes |
| 9 | `v_quality_by_source` | `epd`, `epraccur`, `registrations` | `rows_loaded` & `missing_cost_rows` | `63839/0`, `15717/15717`, `6128/6128` | `63839/0`, `15717/15717`, `6128/6128` (`records` & `pandas`) | Yes |