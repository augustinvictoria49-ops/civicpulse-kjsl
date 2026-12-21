
-- CivicPulse KJSL
-- Week 3 Task 4: Reproducible Review Figures
-- Preliminary figures: closure and resolution are reported separately.

-- FIGURE 1: Total complaints
-- Expected: 29,530

SELECT COUNT(DISTINCT complaint_id) AS total_complaints
FROM fact_complaints;


-- FIGURE 2: Median time to close
-- Uses closure_date.
-- Expected: 15.55 hours

WITH parsed_dates AS (
    SELECT
        COALESCE(
            TRY_STRPTIME(registration_date, '%d-%m-%Y %H:%M'),
            TRY_STRPTIME(registration_date, '%d/%m/%y %I:%M %p')
        ) AS registration_time,
        COALESCE(
            TRY_STRPTIME(closure_date, '%d-%m-%Y %H:%M'),
            TRY_STRPTIME(closure_date, '%d/%m/%y %I:%M %p')
        ) AS completion_time
    FROM fact_complaints
),
durations AS (
    SELECT EPOCH(completion_time - registration_time) / 3600.0
        AS duration_hours
    FROM parsed_dates
    WHERE registration_time IS NOT NULL
      AND completion_time IS NOT NULL
      AND completion_time >= registration_time
)
SELECT ROUND(MEDIAN(duration_hours), 2) AS median_time_to_close_hours
FROM durations;


-- FIGURE 3: Median time to resolve
-- Uses resolved_date.
-- Expected: 49.64 hours

WITH parsed_dates AS (
    SELECT
        COALESCE(
            TRY_STRPTIME(registration_date, '%d-%m-%Y %H:%M'),
            TRY_STRPTIME(registration_date, '%d/%m/%y %I:%M %p')
        ) AS registration_time,
        COALESCE(
            TRY_STRPTIME(resolved_date, '%d-%m-%Y %H:%M'),
            TRY_STRPTIME(resolved_date, '%d/%m/%y %I:%M %p')
        ) AS completion_time
    FROM fact_complaints
),
durations AS (
    SELECT EPOCH(completion_time - registration_time) / 3600.0
        AS duration_hours
    FROM parsed_dates
    WHERE registration_time IS NOT NULL
      AND completion_time IS NOT NULL
      AND completion_time >= registration_time
)
SELECT ROUND(MEDIAN(duration_hours), 2) AS median_time_to_resolve_hours
FROM durations;


-- ADDITIONAL FIGURE: Open backlog
-- Expected: 2,961

SELECT COUNT(DISTINCT complaint_id) AS open_backlog
FROM fact_complaints
WHERE UPPER(TRIM(status)) IN ('OPEN', 'IN PROGRESS');
