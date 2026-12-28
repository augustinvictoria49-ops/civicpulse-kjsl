
from datetime import datetime, date, time
from statistics import median
import duckdb


# ---------------------------------------------------------
# DATE HANDLING
# ---------------------------------------------------------

def parse_date(value):
    """Convert supported date values into Python datetime objects."""

    if value is None:
        return None

    if isinstance(value, datetime):
        return value

    if isinstance(value, date):
        return datetime.combine(value, time.min)

    value = str(value).strip()

    if not value:
        return None

    # Try ISO date formats first.
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(
            tzinfo=None
        )
    except ValueError:
        pass

    date_formats = [
        "%d-%m-%Y %H:%M",
        "%d/%m/%y %I:%M %p",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%Y-%m-%d %H:%M:%S",
    ]

    for date_format in date_formats:
        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            continue

    return None


# ---------------------------------------------------------
# COMPLAINT VOLUME
# ---------------------------------------------------------

def calculate_volume(con):
    """Calculate the number of unique complaint records."""

    result = con.execute("""
        SELECT COUNT(DISTINCT complaint_id)
        FROM fact_complaints
    """).fetchone()

    return result[0]


# ---------------------------------------------------------
# MEDIAN RESOLUTION TIME
# ---------------------------------------------------------

def calculate_median_time_to_resolve(
    con,
    end_date_column="resolved_date"
):
    """
    Calculate median calendar hours from registration
    to the actual or estimated resolution date.

    This is a calendar-hours diagnostic, not a working-hours KPI.
    """

    if end_date_column != "resolved_date":
        raise ValueError(
            "Resolution calculations must use resolved_date."
        )

    rows = con.execute("""
        SELECT registration_date, resolved_date
        FROM fact_complaints
        WHERE resolved_date IS NOT NULL
    """).fetchall()

    durations = []

    for registration, resolution in rows:
        start = parse_date(registration)
        end = parse_date(resolution)

        if start is not None and end is not None and end >= start:
            durations.append(
                (end - start).total_seconds() / 3600
            )

    return median(durations) if durations else None


# ---------------------------------------------------------
# 90TH PERCENTILE RESOLUTION TIME
# ---------------------------------------------------------

def calculate_90th_percentile_time_to_resolve(
    con,
    end_date_column="resolved_date"
):
    """
    Calculate the 90th percentile calendar hours from
    registration to resolution.
    """

    if end_date_column != "resolved_date":
        raise ValueError(
            "Resolution calculations must use resolved_date."
        )

    rows = con.execute("""
        SELECT registration_date, resolved_date
        FROM fact_complaints
        WHERE resolved_date IS NOT NULL
    """).fetchall()

    durations = []

    for registration, resolution in rows:
        start = parse_date(registration)
        end = parse_date(resolution)

        if start is not None and end is not None and end >= start:
            durations.append(
                (end - start).total_seconds() / 3600
            )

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


# ---------------------------------------------------------
# OPEN COMPLAINT BACKLOG
# ---------------------------------------------------------

def calculate_open_backlog(con):
    """Count complaints that remain open or in progress."""

    result = con.execute("""
        SELECT COUNT(DISTINCT complaint_id)
        FROM fact_complaints
        WHERE UPPER(TRIM(status)) IN (
            'OPEN',
            'IN PROGRESS'
        )
    """).fetchone()

    return result[0]


# ---------------------------------------------------------
# TARGET SELECTION
# ---------------------------------------------------------

def get_applicable_target(targets, category_id, registration_date):
    """
    Select the target that applies on the complaint's
    registration date.

    effective_to is treated as an exclusive date.
    """

    applicable_targets = []

    for target in targets:
        (
            target_category_id,
            target_duration,
            target_time_basis,
            effective_from,
            effective_to
        ) = target

        if target_category_id != category_id:
            continue

        if effective_from is not None:
            if registration_date < effective_from:
                continue

        if effective_to is not None:
            if registration_date >= effective_to:
                continue

        applicable_targets.append(
            (target_duration, target_time_basis)
        )

    if len(applicable_targets) != 1:
        return None

    return applicable_targets[0]


# ---------------------------------------------------------
# WORKING-HOUR CALCULATION
# ---------------------------------------------------------

def calculate_working_hours(con, start, end):
    """
    Calculate working hours between two timestamps.

    Calendar rules:
    - Monday to Saturday are working days.
    - Sunday is not a working day.
    - Working hours are 10:00 AM to 5:30 PM.
    - Public holidays are excluded when marked in dim_calendar.
    """

    if start is None or end is None or end < start:
        return None

    calendar_rows = con.execute("""
        SELECT
            calendar_date,
            is_working_day,
            is_public_holiday
        FROM dim_calendar
        WHERE calendar_date >= CAST(? AS DATE)
          AND calendar_date <= CAST(? AS DATE)
        ORDER BY calendar_date
    """, [start.date(), end.date()]).fetchall()

    if not calendar_rows:
        return None

    duration = 0.0

    for calendar_date, is_working_day, is_public_holiday in calendar_rows:

        # Do not count Sundays or other non-working dates.
        if is_working_day is not True:
            continue

        # Exclude dates confirmed as public holidays.
        if is_public_holiday is True:
            continue

        day_start = datetime.combine(
            calendar_date,
            time(10, 0)
        )

        day_end = datetime.combine(
            calendar_date,
            time(17, 30)
        )

        overlap_start = max(start, day_start)
        overlap_end = min(end, day_end)

        if overlap_end > overlap_start:
            duration += (
                overlap_end - overlap_start
            ).total_seconds() / 3600

    return duration


# ---------------------------------------------------------
# RESOLVED WITHIN TARGET
# ---------------------------------------------------------

def calculate_share_resolved_within_allowed_time(con):
    """
    Calculate the percentage of resolved complaints
    that met their applicable category target.

    Resolution is measured using resolved_date.

    24X7 targets use elapsed calendar hours.
    WORKING targets use the existing dim_calendar.
    """

    targets = con.execute("""
        SELECT
            category_id,
            target_duration,
            target_time_basis,
            effective_from,
            effective_to
        FROM fact_targets
    """).fetchall()

    complaints = con.execute("""
        SELECT
            registration_date,
            resolved_date,
            category_id
        FROM fact_complaints
        WHERE resolved_date IS NOT NULL
    """).fetchall()

    within_target = 0
    eligible = 0
    skipped = 0
    working_target_count = 0
    calendar_missing_count = 0

    for registration, resolution, category_id in complaints:

        start = parse_date(registration)
        end = parse_date(resolution)

        if start is None or end is None or end < start:
            skipped += 1
            continue

        applicable_target = get_applicable_target(
            targets,
            category_id,
            start.date()
        )

        if applicable_target is None:
            skipped += 1
            continue

        target_duration, target_time_basis = applicable_target

        if target_time_basis == "24X7":

            duration = (
                end - start
            ).total_seconds() / 3600

        elif target_time_basis == "WORKING":

            working_target_count += 1

            duration = calculate_working_hours(
                con,
                start,
                end
            )

            if duration is None:
                calendar_missing_count += 1
                skipped += 1
                continue

        else:
            skipped += 1
            continue

        eligible += 1

        if duration <= float(target_duration):
            within_target += 1

    percentage = (
        within_target / eligible * 100
        if eligible else None
    )

    return {
        "percentage": percentage,
        "within_target": within_target,
        "eligible": eligible,
        "skipped": skipped,
        "working_target_count": working_target_count,
        "calendar_missing_count": calendar_missing_count,
    }

# ---------------------------------------------------------
# BACKWARD-COMPATIBILITY FUNCTION
# ---------------------------------------------------------

# ---------------------------------------------------------
# ZONE-LEVEL LEAK REPAIR TARGET PERFORMANCE
# ---------------------------------------------------------


def calculate_zone_leak_target_performance(con):
    """
    Calculate leak-repair target performance for each zone.

    Only resolved leakage complaints are included.
    Resolution is measured using resolved_date.

    Each complaint is assessed against the target that
    applied on its registration date.

    Returns each zone's:
    - Resolved leakage complaints
    - Eligible complaints
    - Complaints that met the target
    - Complaints that missed the target
    - Target miss percentage
    - Number of skipped complaints
    - Number with invalid date order

    Results use the working-day calendar and office hours
    defined in dim_calendar.
    """

    targets = con.execute("""
        SELECT
            category_id,
            target_duration,
            target_time_basis,
            effective_from,
            effective_to
        FROM fact_targets
    """).fetchall()

    complaints = con.execute("""
        SELECT
            c.registration_date,
            c.resolved_date,
            c.category_id,
            c.zone_id,
            COALESCE(z.zone_name, 'Unallocated') AS zone_name
        FROM fact_complaints c
        LEFT JOIN dim_zone z
            ON c.zone_id = z.zone_id
        WHERE c.category_id = 1
          AND c.resolved_date IS NOT NULL
    """).fetchall()

    zone_results = {}

    for registration, resolution, category_id, zone_id, zone_name in complaints:

        zone_key = (zone_id, zone_name)

        if zone_key not in zone_results:
            zone_results[zone_key] = {
                "zone_id": zone_id,
                "zone": zone_name,
                "resolved_leak_complaints": 0,
                "eligible": 0,
                "met_target": 0,
                "missed_target": 0,
                "skipped": 0,
                "invalid_date_order": 0,
                "working_target_count": 0,
                "calendar_missing_count": 0
            }

        result = zone_results[zone_key]
        result["resolved_leak_complaints"] += 1

        start = parse_date(registration)
        end = parse_date(resolution)

        if start is None or end is None:
            result["skipped"] += 1
            continue

        # Exclude records where resolution happened
        # before the complaint was registered.
        if end < start:
            result["invalid_date_order"] += 1
            result["skipped"] += 1
            continue

        applicable_target = get_applicable_target(
            targets,
            category_id,
            start.date()
        )

        if applicable_target is None:
            result["skipped"] += 1
            continue

        target_duration, target_time_basis = applicable_target

        if target_time_basis == "24X7":

            duration = (
                end - start
            ).total_seconds() / 3600

        elif target_time_basis == "WORKING":

            result["working_target_count"] += 1

            duration = calculate_working_hours(
                con,
                start,
                end
            )

            if duration is None:
                result["calendar_missing_count"] += 1
                result["skipped"] += 1
                continue

        else:
            result["skipped"] += 1
            continue

        result["eligible"] += 1

        if duration <= float(target_duration):
            result["met_target"] += 1
        else:
            result["missed_target"] += 1

    output = []

    for result in zone_results.values():

        eligible = result["eligible"]
        missed = result["missed_target"]

        result["miss_rate"] = (
            missed / eligible * 100
            if eligible else None
        )

        result["within_target_rate"] = (
            result["met_target"] / eligible * 100
            if eligible else None
        )

        output.append(result)

    output.sort(
        key=lambda row: (
            row["miss_rate"] is not None,
            row["miss_rate"] if row["miss_rate"] is not None else -1,
            row["missed_target"]
        ),
        reverse=True
    )

    return output

def calculate_monthly_leak_target_performance(con):
    """
    Calculate monthly leakage repair target performance.

    Complaints are grouped by their registration month.
    Each complaint is assessed against the leakage target
    that applied on its registration date.
    """

    targets = con.execute("""
        SELECT
            category_id,
            target_duration,
            target_time_basis,
            effective_from,
            effective_to
        FROM fact_targets
    """).fetchall()

    complaints = con.execute("""
        SELECT
            registration_date,
            resolved_date,
            category_id
        FROM fact_complaints
        WHERE category_id = 1
          AND resolved_date IS NOT NULL
    """).fetchall()

    monthly_results = {}

    for registration, resolution, category_id in complaints:

        start = parse_date(registration)

        if start is None:
            continue

        month = start.strftime("%Y-%m")

        if month not in monthly_results:
            monthly_results[month] = {
                "month": month,
                "resolved_leak_complaints": 0,
                "eligible": 0,
                "met_target": 0,
                "missed_target": 0,
                "skipped": 0,
                "invalid_date_order": 0,
                "working_target_count": 0,
                "calendar_missing_count": 0
            }

        result = monthly_results[month]
        result["resolved_leak_complaints"] += 1

        end = parse_date(resolution)

        if end is None:
            result["skipped"] += 1
            continue

        if end < start:
            result["invalid_date_order"] += 1
            result["skipped"] += 1
            continue

        applicable_target = get_applicable_target(
            targets,
            category_id,
            start.date()
        )

        if applicable_target is None:
            result["skipped"] += 1
            continue

        target_duration, target_time_basis = applicable_target

        if target_time_basis == "24X7":

            duration = (
                end - start
            ).total_seconds() / 3600

        elif target_time_basis == "WORKING":

            result["working_target_count"] += 1

            duration = calculate_working_hours(
                con,
                start,
                end
            )

            if duration is None:
                result["calendar_missing_count"] += 1
                result["skipped"] += 1
                continue

        else:
            result["skipped"] += 1
            continue

        result["eligible"] += 1

        if duration <= float(target_duration):
            result["met_target"] += 1
        else:
            result["missed_target"] += 1

    output = []

    for result in monthly_results.values():

        eligible = result["eligible"]

        result["miss_rate"] = (
            result["missed_target"] / eligible * 100
            if eligible else None
        )

        result["within_target_rate"] = (
            result["met_target"] / eligible * 100
            if eligible else None
        )

        output.append(result)

    output.sort(key=lambda row: row["month"])

    return output

def calculate_share_closed_within_allowed_time(con):
    """
    Compatibility wrapper for existing dashboard imports.

    The calculation now measures resolution, not closure.
    """

    return calculate_share_resolved_within_allowed_time(con)


# ---------------------------------------------------------
# BASIC TEST RUN
# ---------------------------------------------------------

if __name__ == "__main__":

    con = duckdb.connect(
        "data/civicpulse.duckdb",
        read_only=True
    )

    print("\nMEDIAN RESOLUTION TIME:")
    print(calculate_median_time_to_resolve(con))

    print("\n90TH PERCENTILE RESOLUTION TIME:")
    print(calculate_90th_percentile_time_to_resolve(con))

    print("\nOPEN COMPLAINT BACKLOG:")
    print(calculate_open_backlog(con))

    print("\nRESOLVED WITHIN TARGET:")
    print(calculate_share_resolved_within_allowed_time(con))

    con.close()
