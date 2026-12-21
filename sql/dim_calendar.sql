
-- Calendar dimension: one row per calendar date from November 2025
-- to October 2026. Public holidays remain unconfirmed.

CREATE TABLE IF NOT EXISTS dim_calendar (
    calendar_date DATE PRIMARY KEY,
    day INTEGER,
    month INTEGER,
    year INTEGER,
    weekday VARCHAR,
    is_working_day BOOLEAN,
    is_public_holiday BOOLEAN
);

INSERT INTO dim_calendar
SELECT
    calendar_date,
    EXTRACT(DAY FROM calendar_date)::INTEGER AS day,
    EXTRACT(MONTH FROM calendar_date)::INTEGER AS month,
    EXTRACT(YEAR FROM calendar_date)::INTEGER AS year,
    STRFTIME(calendar_date, '%A') AS weekday,
    EXTRACT(ISODOW FROM calendar_date) BETWEEN 1 AND 6 AS is_working_day,
    NULL::BOOLEAN AS is_public_holiday
FROM generate_series(
    DATE '2025-11-01',
    DATE '2026-10-31',
    INTERVAL 1 DAY
    ) AS dates(calendar_date)
ON CONFLICT DO NOTHING;
