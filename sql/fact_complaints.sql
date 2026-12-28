
-- This table contains one row for each unique complaint record,
-- identified by its internal complaint_id.

CREATE TABLE IF NOT EXISTS fact_complaints (
    complaint_id VARCHAR PRIMARY KEY,
    registration_date VARCHAR,
    closure_date VARCHAR,
    resolved_date VARCHAR,
    resolved_date_source VARCHAR,
    category_id INTEGER,
    zone_id INTEGER,
    complaint_type VARCHAR,
    status VARCHAR,
    source VARCHAR,
    locality VARCHAR,
    source_month VARCHAR,
    source_file VARCHAR
);

-- Add the new field if the table already existed.
ALTER TABLE fact_complaints
ADD COLUMN IF NOT EXISTS resolved_date_source VARCHAR;

-- Insert complaint records into the reporting table.
INSERT INTO fact_complaints (
    complaint_id,
    registration_date,
    closure_date,
    resolved_date,
    resolved_date_source,
    category_id,
    zone_id,
    complaint_type,
    status,
    source,
    locality,
    source_month,
    source_file
)
SELECT
    c.complaint_id,
    c.registration_date,
    c.closure_date,
    c.resolved_date,
    c.resolved_date_source,
    cat.category_id,
    z.zone_id,
    c.complaint_type,
    c.status,
    c.source,
    c.locality,
    c.source_month,
    c.source_file
FROM complaints c
LEFT JOIN dim_category cat
    ON UPPER(TRIM(c.complaint_type)) = UPPER(TRIM(cat.category_name))
LEFT JOIN dim_zone z
    ON COALESCE(NULLIF(TRIM(c.zone), ''), 'Unallocated') = z.zone_name
ON CONFLICT DO NOTHING;
