-- This table contains one row for each approved complaint resolution target and its effective period.

CREATE TABLE IF NOT EXISTS fact_targets (
    target_id INTEGER PRIMARY KEY,
    category_id INTEGER NOT NULL,
    target_duration INTEGER NOT NULL,
    target_time_basis VARCHAR NOT NULL,
    effective_from DATE,
    effective_to DATE,
    source_file VARCHAR
);

INSERT INTO fact_targets (
    target_id,
    category_id,
    target_duration,
    target_time_basis,
    effective_from,
    effective_to,
    source_file
)
SELECT
    ROW_NUMBER() OVER (ORDER BY cat.category_id)::INTEGER,
    cat.category_id,
    targets.target_duration,
    targets.target_time_basis,
    NULL::DATE,
    NULL::DATE,
    'KJSL_complaints_targets.csv'
FROM (
    VALUES
        ('LEAKAGE', 24, 'WORKING'),
        ('NO WATER', 12, '24X7'),
        ('LOW PRESSURE', 48, 'WORKING'),
        ('SEWER OVERFLOW', 8, '24X7'),
        ('CONTAMINATED WATER', 24, '24X7'),
        ('METER FAULT', 72, 'WORKING')
) AS targets(category_name, target_duration, target_time_basis)
JOIN dim_category cat
    ON cat.category_name = targets.category_name
ON CONFLICT DO NOTHING;