import argparse
from pathlib import Path
import sys

import duckdb
import pandas as pd


# ---------------------------------------------------------
# PROJECT PATHS
# ---------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]

DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"

OUTPUT_PATH = (
    PROJECT_DIR / "dashboard" / "test_exports" / "dashboard_data.csv"
)

METRICS_PATH = (
    PROJECT_DIR / "dashboard" / "test_exports" / "dashboard_metrics.csv"
)

ZONE_PERFORMANCE_PATH = (
    PROJECT_DIR / "dashboard" / "dashboard_zone_leak_performance.csv"
)

MONTHLY_LEAK_PERFORMANCE_PATH = (
    PROJECT_DIR / "dashboard" / "dashboard_monthly_leak_performance.csv"
)

sys.path.insert(0, str(PROJECT_DIR / "src"))


# ---------------------------------------------------------
# IMPORT MEASURES
# ---------------------------------------------------------

from measures import (
    calculate_volume,
    calculate_median_time_to_resolve,
    calculate_90th_percentile_time_to_resolve,
    calculate_open_backlog,
    calculate_share_resolved_within_allowed_time,
    calculate_zone_leak_target_performance,
    calculate_monthly_leak_target_performance,
)


# ---------------------------------------------------------
# DATE FORMATS
# ---------------------------------------------------------

DATE_FORMATS = [
    "%d-%m-%Y %H:%M",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%d/%m/%y %I:%M %p",
    "%d-%m-%Y %I:%M %p",
    "%d/%m/%Y %H:%M",
    "%d-%m-%Y",
    "%Y-%m-%d",
]


def parse_dates(series):
    """Parse supported registration date formats."""

    original = series.astype("string").str.strip()

    parsed = pd.Series(
        pd.NaT,
        index=series.index,
        dtype="datetime64[ns]",
    )

    for date_format in DATE_FORMATS:
        missing = parsed.isna()

        parsed.loc[missing] = pd.to_datetime(
            original.loc[missing],
            format=date_format,
            errors="coerce",
        )

    return parsed.dt.normalize()


# ---------------------------------------------------------
# MAIN EXPORT FUNCTION
# ---------------------------------------------------------

def main():

    global DB_PATH, OUTPUT_PATH, METRICS_PATH
    global ZONE_PERFORMANCE_PATH, MONTHLY_LEAK_PERFORMANCE_PATH

    parser = argparse.ArgumentParser(
        description="Export CivicPulse dashboard data."
    )

    parser.add_argument(
        "--db-path",
        type=Path,
        default=DB_PATH,
        help="DuckDB database to read.",
    )

    parser.add_argument(
        "--output-path",
        type=Path,
        default=OUTPUT_PATH,
        help="Dashboard data CSV output path.",
    )

    parser.add_argument(
        "--metrics-path",
        type=Path,
        default=METRICS_PATH,
        help="Dashboard metrics CSV output path.",
    )

    parser.add_argument(
        "--zone-performance-path",
        type=Path,
        default=ZONE_PERFORMANCE_PATH,
        help="Zone-level leak repair performance CSV output path.",
    )

    parser.add_argument(
        "--monthly-leak-performance-path",
        type=Path,
        default=MONTHLY_LEAK_PERFORMANCE_PATH,
        help="Monthly leak repair performance CSV output path.",
    )

    args = parser.parse_args()

    DB_PATH = args.db_path
    OUTPUT_PATH = args.output_path
    METRICS_PATH = args.metrics_path
    ZONE_PERFORMANCE_PATH = args.zone_performance_path
    MONTHLY_LEAK_PERFORMANCE_PATH = args.monthly_leak_performance_path

    if not DB_PATH.is_absolute():
        DB_PATH = PROJECT_DIR / DB_PATH

    if not OUTPUT_PATH.is_absolute():
        OUTPUT_PATH = PROJECT_DIR / OUTPUT_PATH

    if not METRICS_PATH.is_absolute():
        METRICS_PATH = PROJECT_DIR / METRICS_PATH

    if not ZONE_PERFORMANCE_PATH.is_absolute():
        ZONE_PERFORMANCE_PATH = PROJECT_DIR / ZONE_PERFORMANCE_PATH

    if not MONTHLY_LEAK_PERFORMANCE_PATH.is_absolute():
        MONTHLY_LEAK_PERFORMANCE_PATH = (
            PROJECT_DIR / MONTHLY_LEAK_PERFORMANCE_PATH
        )

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    connection = duckdb.connect(
        str(DB_PATH),
        read_only=True,
    )

    try:

        # -------------------------------------------------
        # LOAD AGGREGATION INPUTS
        # -------------------------------------------------

        data = connection.execute("""
            SELECT
                f.complaint_id,
                f.registration_date,
                f.status,
                COALESCE(
                    c.category_name,
                    'Unallocated'
                ) AS category,
                COALESCE(
                    z.zone_name,
                    'Unallocated'
                ) AS zone
            FROM fact_complaints f
            LEFT JOIN dim_category c
                ON f.category_id = c.category_id
            LEFT JOIN dim_zone z
                ON f.zone_id = z.zone_id
        """).df()

        # -------------------------------------------------
        # CLEAN REGISTRATION DATES
        # -------------------------------------------------

        data["date"] = parse_dates(
            data["registration_date"]
        )

        data["status_clean"] = (
            data["status"]
            .fillna("")
            .astype(str)
            .str.strip()
            .str.upper()
        )

        data = data.dropna(
            subset=["date"]
        ).copy()

        # -------------------------------------------------
        # IDENTIFY OPEN COMPLAINTS
        # -------------------------------------------------

        data["is_open"] = (
            data["status_clean"]
            .isin(["OPEN", "IN PROGRESS"])
            .astype(int)
        )

        # -------------------------------------------------
        # AGGREGATE DASHBOARD DATA
        # -------------------------------------------------

        dashboard_data = (
            data.groupby(
                ["date", "category", "zone"],
                as_index=False,
            )
            .agg(
                total_complaints=(
                    "complaint_id",
                    "nunique",
                ),
                open_backlog=(
                    "is_open",
                    "sum",
                ),
            )
            .sort_values(
                ["date", "category", "zone"]
            )
        )

        # -------------------------------------------------
        # OVERALL COMPLAINT VOLUME AND BACKLOG
        # -------------------------------------------------

        volume = calculate_volume(connection)

        backlog = calculate_open_backlog(connection)

        # -------------------------------------------------
        # RESOLUTION PERFORMANCE
        # -------------------------------------------------

        median_resolved = (
            calculate_median_time_to_resolve(connection)
        )

        p90_resolved = (
            calculate_90th_percentile_time_to_resolve(
                connection
            )
        )

        resolved_within_target = (
            calculate_share_resolved_within_allowed_time(
                connection
            )
        )

        # -------------------------------------------------
        # ZONE-LEVEL LEAK REPAIR PERFORMANCE
        # -------------------------------------------------

        zone_leak_performance = (
            calculate_zone_leak_target_performance(
                connection
            )
        )

        # -------------------------------------------------
        # MONTHLY LEAK REPAIR PERFORMANCE
        # -------------------------------------------------

        monthly_leak_performance = (
            calculate_monthly_leak_target_performance(
                connection
            )
        )

        # -------------------------------------------------
        # RESOLUTION DATE QUALITY
        # -------------------------------------------------

        resolution_sources = connection.execute("""
            SELECT
                UPPER(
                    COALESCE(
                        c.resolved_date_source,
                        'MISSING'
                    )
                ) AS resolution_source,
                COUNT(DISTINCT f.complaint_id) AS record_count
            FROM fact_complaints f
            LEFT JOIN (
                SELECT
                    complaint_id,
                    CASE
                        WHEN COUNT(DISTINCT resolved_date_source) = 1
                        THEN MAX(resolved_date_source)
                        ELSE 'MISSING'
                    END AS resolved_date_source
                FROM complaints
                GROUP BY complaint_id
            ) c
                ON f.complaint_id = c.complaint_id
            GROUP BY 1
        """).fetchall()

        resolution_source_counts = {
            "ACTUAL": 0,
            "ESTIMATED": 0,
            "MISSING": 0,
        }

        for source, count in resolution_sources:

            if source in resolution_source_counts:
                resolution_source_counts[source] += count

    finally:
        connection.close()

    # -----------------------------------------------------
    # CREATE OUTPUT DIRECTORIES
    # -----------------------------------------------------

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    METRICS_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    ZONE_PERFORMANCE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    MONTHLY_LEAK_PERFORMANCE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # -----------------------------------------------------
    # EXPORT DASHBOARD DATA
    # -----------------------------------------------------

    dashboard_data.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    # -----------------------------------------------------
    # EXPORT ZONE-LEVEL LEAK REPAIR PERFORMANCE
    # -----------------------------------------------------

    zone_performance_df = pd.DataFrame(
        zone_leak_performance
    )

    zone_performance_df.to_csv(
        ZONE_PERFORMANCE_PATH,
        index=False,
    )

    # -----------------------------------------------------
    # EXPORT MONTHLY LEAK REPAIR PERFORMANCE
    # -----------------------------------------------------

    monthly_leak_performance_df = pd.DataFrame(
        monthly_leak_performance
    )

    monthly_leak_performance_df.to_csv(
        MONTHLY_LEAK_PERFORMANCE_PATH,
        index=False,
    )

    # -----------------------------------------------------
    # EXPORT RESOLUTION METRICS
    # -----------------------------------------------------

    metrics = pd.DataFrame([{

        "total_complaints": volume,

        "open_backlog": backlog,

        "median_time_to_resolve": median_resolved,

        "p90_time_to_resolve": p90_resolved,

        "resolved_within_target": (
            resolved_within_target["percentage"]
        ),

        "resolved_within_target_count": (
            resolved_within_target["within_target"]
        ),

        "eligible_resolved_complaints": (
            resolved_within_target["eligible"]
        ),

        "skipped_resolved_complaints": (
            resolved_within_target["skipped"]
        ),

        "working_target_count": (
            resolved_within_target["working_target_count"]
        ),

        "calendar_missing_count": (
            resolved_within_target["calendar_missing_count"]
        ),

        "actual_resolution_dates": (
            resolution_source_counts["ACTUAL"]
        ),

        "estimated_resolution_dates": (
            resolution_source_counts["ESTIMATED"]
        ),

        "missing_resolution_dates": (
            resolution_source_counts["MISSING"]
        ),

    }])

    metrics.to_csv(
        METRICS_PATH,
        index=False,
    )

    # -----------------------------------------------------
    # EXPORT SUMMARY
    # -----------------------------------------------------

    print("\nDASHBOARD DATA EXPORT COMPLETED")

    print(
        f"Dashboard rows exported: {len(dashboard_data):,}"
    )

    print(f"Dashboard data: {OUTPUT_PATH}")

    print(f"Headline measures: {METRICS_PATH}")

    print(
        f"Zone leak performance: {ZONE_PERFORMANCE_PATH}"
    )

    print(
        f"Monthly leak performance: {MONTHLY_LEAK_PERFORMANCE_PATH}"
    )

    print("\nRESOLUTION PERFORMANCE:")

    print(metrics.to_string(index=False))

    print("\nZONE-LEVEL LEAK REPAIR PERFORMANCE:")

    print(zone_performance_df.to_string(index=False))

    print("\nMONTHLY LEAK REPAIR PERFORMANCE:")

    print(monthly_leak_performance_df.to_string(index=False))

    print("\nRESOLUTION DATE SOURCES:")

    print(
        f"Actual: {resolution_source_counts['ACTUAL']:,}"
    )

    print(
        f"Estimated: {resolution_source_counts['ESTIMATED']:,}"
    )

    print(
        f"Missing: {resolution_source_counts['MISSING']:,}"
    )

    print(
        "\nCustomer names, phone numbers and complaint IDs "
        "are not included in the exported dashboard files."
    )


if __name__ == "__main__":
    main()