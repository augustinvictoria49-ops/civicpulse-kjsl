-- This table contains one row for each unique complaint record,
-- identified by its internal complaint_id.

CREATE TABLE IF NOT EXISTS fact_complaints (
    complaint_id VARCHAR PRIMARY KEY,
    registration_date VARCHAR,
    closure_date VARCHAR,
    resolved_date VARCHAR,
    category_id INTEGER,
    zone_id INTEGER,
    complaint_type VARCHAR,
    status VARCHAR,
    source VARCHAR,
    locality VARCHAR,
    source_month VARCHAR,
    source_file VARCHAR
);

INSERT INTO fact_complaints
SELECT
    c.complaint_id,
    c.registration_date,
    c.closure_date,
    c.resolved_date,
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
    ON UPPER(TRIM(c.complaint_type)) = cat.category_name
LEFT JOIN dim_zone z
    ON COALESCE(NULLIF(TRIM(c.zone), ''), 'Unallocated') = z.zone_name
ON CONFLICT DO NOTHING;