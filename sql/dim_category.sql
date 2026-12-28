
-- This table contains one row for each approved standardised
-- KJSL complaint category.

CREATE TABLE IF NOT EXISTS dim_category (
    category_id INTEGER PRIMARY KEY,
    category_name VARCHAR NOT NULL UNIQUE,
    description VARCHAR
);

INSERT INTO dim_category (
    category_id,
    category_name,
    description
)
VALUES
    (1, 'LEAKAGE', 'Water leakage complaints'),
    (2, 'NO WATER', 'No water supply complaints'),
    (3, 'LOW PRESSURE', 'Low water pressure complaints'),
    (4, 'SEWER OVERFLOW', 'Sewer overflow complaints'),
    (5, 'CONTAMINATED WATER', 'Contaminated water complaints'),
    (6, 'METER FAULT', 'Water meter fault complaints')
ON CONFLICT (category_id) DO NOTHING;
