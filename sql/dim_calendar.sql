
-- Calendar dimension: one row per calendar date from November 2025
-- to October 2026.
--
-- IMPORTANT:
-- The BRD documents Monday-Saturday as working days and Sundays
-- as non-working days, with public holidays excluded.
-- These rules are PROVISIONAL pending confirmation from Sunita Joshi.
--
-- Do not use these provisional working-day values for final
-- working-time calculations until KJSL confirms the rules.
--
-- NULL in is_public_holiday means the holiday status is not yet known.
-- It does NOT mean that the date is confirmed as a non-holiday.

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

    -- Provisional BRD rule: Monday-Saturday are working days.
    -- Sunday is excluded. Awaiting confirmation from KJSL.
    EXTRACT(ISODOW FROM calendar_date) BETWEEN 1 AND 6
        AS is_working_day,

    -- Holiday dates have not yet been confirmed.
    NULL::BOOLEAN AS is_public_holiday

FROM generate_series(
    DATE '2025-11-01',
    DATE '2026-10-31',
    INTERVAL 1 DAY
) AS dates(calendar_date)

ON CONFLICT (calendar_date) DO NOTHING;
