# Week 6 Project 2 — SQL Views Reference

## Overview
`sql/02_views.sql` defines three analytical and operational views over `records` and `rejected_records` in `project2_db`:
- `v_monthly_summary`
- `v_top_segments`
- `v_quality_by_source`

---

## 1. `v_monthly_summary`
- **Business / Operational Question:** How many records were loaded into PostgreSQL in each load month, how many have prescribing cost data (`epd`), and what are the aggregate and median prescribing costs?
- **Primary Audience:** Data engineers and delivery leads monitoring ingestion batches and overall dataset volume.
- **What One Row Represents:** One PostgreSQL ingestion month (`date_trunc('month', created_at)::date`).
- **Caveat (Issue 21 — Load Month vs. Prescribing Period):** `records.created_at` captures ingestion timestamp rather than a clinical prescribing/event date. Because the initial full load occurred in December 2026, all `85,684` rows currently fall under `2026-12-01` (`costed_record_count = 63,839`). Treat this view as an **ingestion/batch load summary** rather than a multi-month clinical time series until additional monthly loads are ingested.
- **Columns:**
  - `load_month`: Ingestion month (`date`).
  - `record_count`: Total loaded rows in `records` for that load month.
  - `costed_record_count`: Count of rows in that load month with non-null `actual_cost` (`63,839` `epd` rows).
  - `total_actual_cost`: Sum of `actual_cost` (`numeric(14,2)`), equal to `3,821,278.42`.
  - `median_actual_cost`: Median (`percentile_cont(0.5)`) of non-null `actual_cost` (`numeric(12,2)`), equal to `13.18`.

---

## 2. `v_top_segments`
- **Business / Operational Question:** Which GP practices account for the highest prescribing expenditure (`actual_cost`) and item volume (`quantity`), and how do they rank?
- **Primary Audience:** Healthcare analytics stakeholders and service delivery leads reviewing practice-level cost concentration.
- **What One Row Represents:** One GP practice (`practice_code`) with its `practice_name`, `postcode`, `record_count`, `total_cost`, `total_quantity`, and `cost_rank` (`rank()` ordered by `total_cost DESC, record_count DESC, practice_code ASC`, assigning a unique rank to every row).
- **Caveat (Issue 22 — Source Scope on `record_count`):** `total_cost` and `total_quantity` aggregate `actual_cost` and `quantity`, which are populated on `epd` prescribing rows (`epraccur` and `registrations` rows have `NULL` `actual_cost` and `quantity`). When `record_count` aggregates across all sources for a `practice_code`, it can include non-`epd` reference/registration rows alongside `epd` rows (for example, `J82155` shows `209` rows in `records`: `207` `epd`, `1` `epraccur`, and `1` `registrations`). When comparing strictly to `epd` prescribing row counts, filter `records` to `source = 'epd'` or account for non-`epd` rows.
- **Columns:**
  - `practice_code`: NHS practice identifier.
  - `practice_name`: Practice name.
  - `postcode`: Practice postcode.
  - `record_count`: Count of `records` rows for the practice (`85,684` summed across all practices).
  - `total_cost`: Total `actual_cost` (`numeric(14,2)`, `3,821,278.42` summed across all practices).
  - `total_quantity`: Total `quantity` (`numeric(12,2)`).
  - `cost_rank`: Unique rank (`rank()`) ordered by `total_cost DESC, record_count DESC, practice_code ASC` (`1` = highest cost, `PORTSDOWN GROUP PRACTICE` / `J82155` at `43,780.79`).

---

## 3. `v_quality_by_source`
- **Business / Operational Question:** How many rows were loaded vs. rejected per source, what is the rejection rate, how many rows lack `actual_cost`, and what is the most frequent rejection reason per source?
- **Primary Audience:** Data quality engineers and pipeline operators auditing source-level ingestion health.
- **What One Row Represents:** One ingestion `source` (`epd`, `epraccur`, `registrations`, or any rejected source).
- **Columns:**
  - `source`: Source identifier (`text`).
  - `rows_loaded`: Count of active rows in `records` for that source (`63,839` `epd`, `15,717` `epraccur`, `6,128` `registrations`).
  - `rows_rejected`: Count of unresolved rows in `rejected_records` for that source (`0` after clean full load).
  - `rejection_rate_pct`: `(rows_rejected / (rows_loaded + rows_rejected)) * 100` (`numeric(6,2)`, safe against division by zero).
  - `missing_cost_rows`: Rows in `records` where `actual_cost IS NULL` (`0` for `epd`; `15,717` for `epraccur` and `6,128` for `registrations` because those sources do not carry prescribing costs).
  - `most_common_rejection_reason`: Most frequent `reason` in `rejected_records` for that source (`NULL` when `rows_rejected = 0`).