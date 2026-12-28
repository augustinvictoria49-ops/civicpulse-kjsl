-- Approved KJSL complaint resolution targets.
-- effective_to is exclusive:
-- the old leakage target ends on 1 April 2026.
-- the new leakage target starts on 1 April 2026.

CREATE TABLE IF NOT EXISTS fact_targets (
    target_id INTEGER PRIMARY KEY,
    category_id INTEGER NOT NULL,
    target_duration INTEGER NOT NULL,
    target_time_basis VARCHAR NOT NULL,
    effective_from DATE,
    effective_to DATE,
    source_file VARCHAR
);

-- Remove the previous version of this target set so that
-- rerunning the pipeline does not create duplicate targets.
DELETE FROM fact_targets
WHERE source_file = 'KJSL_complaints_targets.csv';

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
    targets.target_id,
    cat.category_id,
    targets.target_duration,
    targets.target_time_basis,
    targets.effective_from,
    targets.effective_to,
    'KJSL_complaints_targets.csv'
FROM (
    VALUES
        -- Leakage: target before 1 April 2026
        (1, 'LEAKAGE', 48, 'WORKING',
            DATE '2025-11-01', DATE '2026-04-01'),

        -- Leakage: target from 1 April 2026
        (2, 'LEAKAGE', 24, 'WORKING',
            DATE '2026-04-01', NULL),

        (3, 'NO WATER', 12, '24X7',
            DATE '2025-11-01', NULL),

        (4, 'LOW PRESSURE', 48, 'WORKING',
            DATE '2025-11-01', NULL),

        (5, 'SEWER OVERFLOW', 8, '24X7',
            DATE '2025-11-01', NULL),

        (6, 'CONTAMINATED WATER', 24, '24X7',
            DATE '2025-11-01', NULL),

        (7, 'METER FAULT', 72, 'WORKING',
            DATE '2025-11-01', NULL)

) AS targets(
    target_id,
    category_name,
    target_duration,
    target_time_basis,
    effective_from,
    effective_to
)
JOIN dim_category cat
    ON UPPER(TRIM(cat.category_name)) = targets.category_name;