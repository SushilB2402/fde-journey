CREATE TABLE IF NOT EXISTS records (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source text NOT NULL,
    source_row integer NOT NULL,
    practice_code text NOT NULL,
    practice_name text,
    postcode text,
    status text,
    patient_count numeric(12,2),
    quantity numeric(12,2),
    actual_cost numeric(12,2),
    snomed_code text,
    created_at timestamp with time zone NOT NULL DEFAULT now(),
    updated_at timestamp with time zone NOT NULL DEFAULT now(),
    CONSTRAINT uq_records_source_row UNIQUE (source, source_row),
    CONSTRAINT records_actual_cost_check CHECK (actual_cost IS NULL OR actual_cost <> 'NaN'::numeric),
    CONSTRAINT records_patient_count_check CHECK (patient_count IS NULL OR patient_count <> 'NaN'::numeric),
    CONSTRAINT records_quantity_check CHECK (quantity IS NULL OR quantity <> 'NaN'::numeric)
);

-- Speeds up filtering and grouping by practice identifier
CREATE INDEX IF NOT EXISTS idx_records_practice_code ON records USING btree (practice_code);

-- Speeds up lookups and aggregations by clinical SNOMED code
CREATE INDEX IF NOT EXISTS idx_records_snomed_code ON records USING btree (snomed_code);

-- Speeds up postcode-level filtering and grouping
CREATE INDEX IF NOT EXISTS idx_records_postcode ON records USING btree (postcode);

CREATE TABLE IF NOT EXISTS rejected_records (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source text NOT NULL,
    source_row integer NOT NULL,
    reason text NOT NULL,
    raw_record jsonb NOT NULL,
    rejected_at timestamp with time zone NOT NULL DEFAULT now(),
    CONSTRAINT uq_rejected_records_source_row UNIQUE (source, source_row)
);

-- Speeds up auditing rejected rows by rejection timestamp
CREATE INDEX IF NOT EXISTS idx_rejected_records_rejected_at ON rejected_records USING btree (rejected_at);

CREATE TABLE IF NOT EXISTS quality_results (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id text NOT NULL,
    rule_id text NOT NULL,
    severity text NOT NULL DEFAULT 'ERROR',
    status text NOT NULL,
    failed_count integer NOT NULL DEFAULT 0,
    total_count integer NOT NULL DEFAULT 0,
    checked_at timestamp with time zone NOT NULL DEFAULT now(),
    CONSTRAINT uq_quality_results_run_rule UNIQUE (run_id, rule_id)
);

-- Ensure severity exists even when re-running against an existing quality_results table
ALTER TABLE quality_results
    ADD COLUMN IF NOT EXISTS severity text NOT NULL DEFAULT 'ERROR';

-- Speeds up filtering audit results by validation rule
CREATE INDEX IF NOT EXISTS idx_quality_results_rule_id ON quality_results USING btree (rule_id);

