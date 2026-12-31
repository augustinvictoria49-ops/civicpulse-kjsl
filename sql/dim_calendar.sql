-- Calendar dimension: one row per calendar date from November 2025
-- to October 2026.
--
-- Client-confirmed calendar rules:
-- - Monday through Saturday are working days.
-- - Sunday is a non-working day.
-- - Public holidays are excluded from working-time calculations
--   when is_public_holiday is TRUE in dim_calendar.
--
-- IMPORTANT REBUILD NOTE:
-- This SQL creates the calendar date spine and derives the weekday
-- working-day flag. It currently initializes is_public_holiday to NULL;
-- it does not contain the approved holiday-date source data.
-- On an existing database, ON CONFLICT DO NOTHING preserves calendar
-- rows already populated with approved flags. On a clean database,
-- approved public-holiday flags must be restored from the existing
-- authorised calendar source before treating a rebuild as an exact
-- reproduction of the final target-compliance results.
--
-- NULL is an unpopulated holiday flag, not confirmation that a date
-- is a non-holiday. Do not invent holiday dates to fill it.

CREATE TABLE IF NOT EXISTS dim_calendar (
    calendar_date DATE PRIMARY KEY,
    day INTEGER,
    month INTEGER,
    year INTEGER,
    weekday VARCHAR,
    is_working_day BOOLEAN,
    is_public_holiday BOOLEAN
);

INSERT INTO dim_calendar (
    calendar_date,
    day,
    month,
    year,
    weekday,
    is_working_day,
    is_public_holiday
)
SELECT
    calendar_date::DATE AS calendar_date,
    EXTRACT(DAY FROM calendar_date)::INTEGER AS day,
    EXTRACT(MONTH FROM calendar_date)::INTEGER AS month,
    EXTRACT(YEAR FROM calendar_date)::INTEGER AS year,
    STRFTIME(calendar_date, '%A') AS weekday,

    -- Client-confirmed rule: Monday-Saturday are working days.
    -- Sunday is excluded.
    EXTRACT(ISODOW FROM calendar_date) BETWEEN 1 AND 6
        AS is_working_day,

    -- Holiday classifications must come from the approved calendar.
    NULL::BOOLEAN AS is_public_holiday

FROM generate_series(
    DATE '2025-11-01',
    DATE '2026-10-31',
    INTERVAL 1 DAY
) AS dates(calendar_date)

ON CONFLICT (calendar_date) DO NOTHING;
