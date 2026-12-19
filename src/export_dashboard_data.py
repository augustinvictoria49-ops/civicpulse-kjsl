
from pathlib import Path
import sys

import duckdb
import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"
OUTPUT_PATH = PROJECT_DIR / "dashboard" / "dashboard_data.csv"
METRICS_PATH = PROJECT_DIR / "dashboard" / "dashboard_metrics.csv"

sys.path.insert(0, str(PROJECT_DIR / "src"))

from measures import (
    calculate_volume,
    calculate_median_time_to_close,
    calculate_90th_percentile_time_to_close,
    calculate_open_backlog,
    calculate_share_closed_within_allowed_time,
)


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


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    connection = duckdb.connect(
        str(DB_PATH),
        read_only=True,
    )

    try:
        # Export aggregate dashboard data
        data = connection.execute("""
            SELECT
                f.complaint_id,
                f.registration_date,
                f.status,
                COALESCE(c.category_name, 'Unallocated') AS category,
                COALESCE(z.zone_name, 'Unallocated') AS zone
            FROM fact_complaints f
            LEFT JOIN dim_category c
                ON f.category_id = c.category_id
            LEFT JOIN dim_zone z
                ON f.zone_id = z.zone_id
        """).df()

        data["date"] = parse_dates(data["registration_date"])

        data["status_clean"] = (
            data["status"]
            .fillna("")
            .str.strip()
            .str.upper()
        )

        data = data.dropna(subset=["date"]).copy()

        data["is_open"] = data["status_clean"].isin(
            ["OPEN", "IN PROGRESS"]
        ).astype(int)

        dashboard_data = (
            data.groupby(["date", "category", "zone"])
            .agg(
                total_complaints=("complaint_id", "nunique"),
                open_backlog=("is_open", "sum"),
            )
            .reset_index()
            .sort_values(["date", "category", "zone"])
        )

        # Overall volume and backlog
        volume = calculate_volume(connection)
        backlog = calculate_open_backlog(connection)

        # Performance using closure date
        median_closed = calculate_median_time_to_close(
            connection, "closure_date"
        )

        p90_closed = calculate_90th_percentile_time_to_close(
            connection, "closure_date"
        )

        closed_within_target = (
            calculate_share_closed_within_allowed_time(
                connection, "closure_date"
            )
        )

        # Performance using resolved date
        median_resolved = calculate_median_time_to_close(
            connection, "resolved_date"
        )

        p90_resolved = calculate_90th_percentile_time_to_close(
            connection, "resolved_date"
        )

        resolved_within_target = (
            calculate_share_closed_within_allowed_time(
                connection, "resolved_date"
            )
        )

    finally:
        connection.close()

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    dashboard_data.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    metrics = pd.DataFrame([{
        "total_complaints": volume,
        "median_time_to_close": median_closed,
        "p90_time_to_close": p90_closed,
        "closed_within_target": closed_within_target["percentage"],
        "median_time_to_resolve": median_resolved,
        "p90_time_to_resolve": p90_resolved,
        "resolved_within_target": resolved_within_target["percentage"],
        "open_backlog": backlog,
    }])

    metrics.to_csv(
        METRICS_PATH,
        index=False,
    )

    print("Dashboard data export completed.")
    print(f"Dashboard rows exported: {len(dashboard_data):,}")
    print(f"Dashboard data: {OUTPUT_PATH}")
    print(f"Headline measures: {METRICS_PATH}")
    print("\nPerformance metrics:")
    print(metrics.to_string(index=False))
    print(
        "\nCustomer names, phone numbers and complaint IDs "
        "were not exported."
    )


if __name__ == "__main__":
    main()
