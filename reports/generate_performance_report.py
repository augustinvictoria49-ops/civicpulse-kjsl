
from pathlib import Path
import sys

import duckdb

# Locate the main project folder
PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"
REPORT_PATH = PROJECT_DIR / "reports" / "performance_report.md"

# Import the five measures from the shared measures module
sys.path.insert(0, str(PROJECT_DIR / "src"))

from measures import (
    calculate_volume,
    calculate_median_time_to_close,
    calculate_90th_percentile_time_to_close,
    calculate_open_backlog,
    calculate_share_closed_within_allowed_time,
)


def generate_report():
    if not DB_PATH.exists():
        raise FileNotFoundError("The CivicPulse database was not found.")

    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        volume = calculate_volume(con)
        backlog = calculate_open_backlog(con)

        results = {}

        for date_column in ["closure_date", "resolved_date"]:
            median = calculate_median_time_to_close(con, date_column)
            p90 = calculate_90th_percentile_time_to_close(
                con, date_column
            )
            within_target = calculate_share_closed_within_allowed_time(
                con, date_column
            )

            results[date_column] = {
                "median": median,
                "p90": p90,
                "within_target": within_target,
            }

    finally:
        con.close()

    report = [
        "# CivicPulse - KJSL Complaint Performance Report",
        "",
        "**Reporting period:** November 2025 – October 2026",
        "",
        "**Important:** These are preliminary calculations. "
        "The official resolution endpoint and public-holiday "
        "treatment still require client confirmation.",
        "",
        "## Overall Measures",
        "",
        f"- Total complaints: {volume:,}",
        f"- Open backlog: {backlog:,}",
        "",
        "## Resolution Measures",
        "",
        "| Measure | Closure date | Resolved date |",
        "|---|---:|---:|",
    ]

    closure = results["closure_date"]
    resolved = results["resolved_date"]

    def display_hours(value):
        return f"{value:.2f} hours" if value is not None else "N/A"

    report.extend([
        (
            f"| Median time to close | "
            f"{display_hours(closure['median'])} | "
            f"{display_hours(resolved['median'])} |"
        ),
        (
            f"| 90th percentile time | "
            f"{display_hours(closure['p90'])} | "
            f"{display_hours(resolved['p90'])} |"
        ),
        (
            f"| Closed within target | "
            f"{closure['within_target']['percentage']:.1f}% | "
            f"{resolved['within_target']['percentage']:.1f}% |"
        ),
        "",
        "## Within-Target Details",
        "",
        (
            f"- Closure date: "
            f"{closure['within_target']['within_target']:,} "
            f"within target out of "
            f"{closure['within_target']['eligible']:,} eligible complaints."
        ),
        (
            f"- Resolved date: "
            f"{resolved['within_target']['within_target']:,} "
            f"within target out of "
            f"{resolved['within_target']['eligible']:,} eligible complaints."
        ),
        "",
        "## Calculation Notes",
        "",
        "- All measures are imported from the shared measures module.",
        "- Public holidays are not yet excluded from working-time calculations.",
        "- Results remain preliminary pending client confirmation.",
        "- This report contains aggregate figures only; no customer names "
        "or phone numbers are included.",
    ])

    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    print("Performance report generated successfully.")
    print(f"Report location: {REPORT_PATH}")


if __name__ == "__main__":
    generate_report()
