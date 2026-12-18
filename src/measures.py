
from datetime import datetime
from statistics import median
import duckdb


def parse_date(value):
    """Convert supported complaint date formats into Python datetime values."""
    if value is None:
        return None

    value = str(value).strip()

    if not value:
        return None

    date_formats = [
        "%d-%m-%Y %H:%M",
        "%d/%m/%y %I:%M %p",
    ]

    for date_format in date_formats:
        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            continue

    return None


def calculate_volume(con):
    """Calculate the total number of valid complaints."""
    result = con.execute("""
        SELECT COUNT(DISTINCT complaint_id)
        FROM fact_complaints
    """).fetchone()

    return result[0]


def calculate_median_time_to_close(con, end_date_column="closure_date"):
    """
    Calculate median calendar hours from registration to completion.
    This is a preliminary diagnostic, not the final working-hours measure.
    """
    if end_date_column not in ("resolved_date", "closure_date"):
        raise ValueError("Use resolved_date or closure_date.")

    rows = con.execute(f"""
        SELECT registration_date, {end_date_column}
        FROM fact_complaints
        WHERE {end_date_column} IS NOT NULL
    """).fetchall()

    durations = []

    for registration, completion in rows:
        start = parse_date(registration)
        end = parse_date(completion)

        if start is not None and end is not None and end >= start:
            durations.append((end - start).total_seconds() / 3600)

    return median(durations) if durations else None



def calculate_90th_percentile_time_to_close(con, end_date_column="closure_date"):
    """
    Calculate the 90th percentile calendar hours from registration to completion.
    This is a preliminary diagnostic, not the final working-hours measure.
    """
    if end_date_column not in ("resolved_date", "closure_date"):
        raise ValueError("Use resolved_date or closure_date.")

    rows = con.execute(f"""
        SELECT registration_date, {end_date_column}
        FROM fact_complaints
        WHERE {end_date_column} IS NOT NULL
    """).fetchall()

    durations = []

    for registration, completion in rows:
        start = parse_date(registration)
        end = parse_date(completion)

        if start is not None and end is not None and end >= start:
            durations.append((end - start).total_seconds() / 3600)

    if not durations:
        return None

    durations.sort()

    position = (len(durations) - 1) * 0.90
    lower = int(position)
    upper = min(lower + 1, len(durations) - 1)
    fraction = position - lower

    return durations[lower] + (
        durations[upper] - durations[lower]
    ) * fraction


def calculate_open_backlog(con):
    """
    Calculate the number of complaints that are open
    or currently in progress.
    """
    result = con.execute("""
        SELECT COUNT(DISTINCT complaint_id)
        FROM fact_complaints
        WHERE UPPER(TRIM(status)) IN ('OPEN', 'IN PROGRESS')
    """).fetchone()

    return result[0]


def calculate_share_closed_within_allowed_time(
    con,
    end_date_column="closure_date"
):
    """
    Calculate the preliminary percentage of completed complaints
    resolved within their category target.

    WORKING targets use Monday-Saturday working days.
    24X7 targets use elapsed calendar hours.

    Public holidays are not excluded because holiday flags
    are currently missing from dim_calendar.
    """

    if end_date_column not in ("resolved_date", "closure_date"):
        raise ValueError("Use resolved_date or closure_date.")

    rows = con.execute(f"""
        SELECT
            f.registration_date,
            f.{end_date_column},
            f.category_id,
            t.target_duration,
            t.target_time_basis
        FROM fact_complaints f
        INNER JOIN fact_targets t
            ON f.category_id = t.category_id
        WHERE UPPER(TRIM(f.status)) IN ('CLOSED', 'RESOLVED')
          AND f.{end_date_column} IS NOT NULL
    """).fetchall()

    within_target = 0
    eligible = 0

    for registration, completion, category_id, target, basis in rows:
        start = parse_date(registration)
        end = parse_date(completion)

        if start is None or end is None or end < start:
            continue

        if basis == "24X7":
            duration = (end - start).total_seconds() / 3600

        elif basis == "WORKING":
            calendar_rows = con.execute("""
                SELECT calendar_date
                FROM dim_calendar
                WHERE calendar_date >= CAST(? AS DATE)
                  AND calendar_date <= CAST(? AS DATE)
                  AND is_working_day = TRUE
            """, [start.date(), end.date()]).fetchall()

            duration = 0.0

            for (working_date,) in calendar_rows:
                day_start = datetime.combine(
                    working_date,
                    datetime.min.time()
                ).replace(hour=10)

                day_end = datetime.combine(
                    working_date,
                    datetime.min.time()
                ).replace(hour=17, minute=30)

                overlap_start = max(start, day_start)
                overlap_end = min(end, day_end)

                if overlap_end > overlap_start:
                    duration += (
                        overlap_end - overlap_start
                    ).total_seconds() / 3600

        else:
            continue

        eligible += 1

        if duration <= float(target):
            within_target += 1

    percentage = (
        within_target / eligible * 100
        if eligible else None
    )

    return {
        "percentage": percentage,
        "within_target": within_target,
        "eligible": eligible
    }

if __name__ == "__main__":
    con = duckdb.connect("data/civicpulse.duckdb", read_only=True)

    print("Median using resolved_date:")
    print(calculate_median_time_to_close(con, "resolved_date"))

    print("Median using closure_date:")
    print(calculate_median_time_to_close(con, "closure_date"))

    print("P90 using resolved_date:")
    print(calculate_90th_percentile_time_to_close(con, "resolved_date"))

    print("P90 using closure_date:")
    print(calculate_90th_percentile_time_to_close(con, "closure_date"))

    print("Open backlog:")
    print(calculate_open_backlog(con))

    print("Within-target result:")
    print(calculate_share_closed_within_allowed_time(con))

    con.close()
