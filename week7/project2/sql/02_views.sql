DROP VIEW IF EXISTS v_monthly_summary;
CREATE VIEW v_monthly_summary AS
SELECT
    date_trunc('month', created_at)::date AS load_month,
    count(*)::bigint AS record_count,
    count(actual_cost)::bigint AS costed_record_count,
    COALESCE(sum(actual_cost), 0)::numeric(14,2) AS total_actual_cost,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY actual_cost)::numeric(14,2) AS median_actual_cost
FROM records
WHERE created_at IS NOT NULL
GROUP BY date_trunc('month', created_at)::date
ORDER BY load_month;

DROP VIEW IF EXISTS v_top_segments;
CREATE VIEW v_top_segments AS
WITH practice_agg AS (
    SELECT
        practice_code,
        max(practice_name) AS practice_name,
        max(postcode) AS postcode,
        count(*)::bigint AS record_count,
        COALESCE(sum(actual_cost), 0)::numeric(14,2) AS total_cost,
        COALESCE(sum(quantity), 0)::numeric(14,2) AS total_quantity
    FROM records
    WHERE practice_code IS NOT NULL
    GROUP BY practice_code
)
SELECT
    practice_code,
    practice_name,
    postcode,
    record_count,
    total_cost,
    total_quantity,
    rank() OVER (ORDER BY total_cost DESC, record_count DESC, practice_code ASC) AS cost_rank
FROM practice_agg;

DROP VIEW IF EXISTS v_quality_by_source;
CREATE VIEW v_quality_by_source AS
WITH rec_by_source AS (
    SELECT
        source,
        count(*)::bigint AS rows_loaded,
        count(*) FILTER (WHERE actual_cost IS NULL)::bigint AS missing_cost_rows
    FROM records
    GROUP BY source
),
rej_by_source AS (
    SELECT
        source,
        count(*)::bigint AS rows_rejected,
        mode() WITHIN GROUP (ORDER BY reason) AS most_common_rejection_reason
    FROM rejected_records
    GROUP BY source
)
SELECT
    COALESCE(r.source, j.source) AS source,
    COALESCE(r.rows_loaded, 0)::bigint AS rows_loaded,
    COALESCE(j.rows_rejected, 0)::bigint AS rows_rejected,
    ROUND(
        (COALESCE(j.rows_rejected, 0)::numeric / NULLIF(COALESCE(r.rows_loaded, 0) + COALESCE(j.rows_rejected, 0), 0)) * 100,
        2
    )::numeric(6,2) AS rejection_rate_pct,
    COALESCE(r.missing_cost_rows, 0)::bigint AS missing_cost_rows,
    j.most_common_rejection_reason
FROM rec_by_source r
FULL OUTER JOIN rej_by_source j
    ON r.source = j.source
ORDER BY source;