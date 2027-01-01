from pathlib import Path
import argparse

import duckdb


PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"


def inspect_calendar(db_path):
    """Read calendar flags without modifying the DuckDB database."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        table_exists = con.execute("""
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_name = 'dim_calendar'
        """).fetchone()[0]

        if not table_exists:
            raise RuntimeError(
                "The dim_calendar table is not present in this database."
            )

        summary = con.execute("""
            SELECT
                COUNT(*) AS total_dates,
                COUNT(*) FILTER (
                    WHERE is_working_day IS TRUE
                ) AS flagged_working_days,
                COUNT(*) FILTER (
                    WHERE is_working_day IS FALSE
                ) AS flagged_non_working_days,
                COUNT(*) FILTER (
                    WHERE is_working_day IS NULL
                ) AS missing_working_day_flags,
                COUNT(*) FILTER (
                    WHERE is_public_holiday IS TRUE
                ) AS flagged_public_holidays,
                COUNT(*) FILTER (
                    WHERE is_public_holiday IS FALSE
                ) AS flagged_non_holidays,
                COUNT(*) FILTER (
                    WHERE is_public_holiday IS NULL
                ) AS unknown_holiday_flags,
                COUNT(*) FILTER (
                    WHERE EXTRACT(ISODOW FROM calendar_date) = 7
                      AND is_working_day IS TRUE
                ) AS sundays_marked_working
            FROM dim_calendar
        """).fetchone()

        known_holidays = con.execute("""
            SELECT calendar_date, weekday, is_working_day, is_public_holiday
            FROM dim_calendar
            WHERE is_public_holiday IS TRUE
            ORDER BY calendar_date
        """).fetchall()

        print("\nCALENDAR FLAG AUDIT (READ ONLY)")
        print("--------------------------------")
        labels = [
            "Total dates",
            "Flagged working days",
            "Flagged non-working days",
            "Missing working-day flags",
            "Flagged public holidays",
            "Flagged non-holidays",
            "Unknown holiday flags",
            "Sundays marked as working",
        ]
        for label, value in zip(labels, summary):
            print(f"{label}: {value}")

        print("\nDates marked as public holidays:")
        if known_holidays:
            for row in known_holidays:
                print(row)
        else:
            print("No dates are currently marked as public holidays.")

        return summary, known_holidays
    finally:
        con.close()


def main():
    parser = argparse.ArgumentParser(
        description="Inspect dim_calendar flags without changing the database."
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the CivicPulse DuckDB database.",
    )
    args = parser.parse_args()
    inspect_calendar(args.db_path)


if __name__ == "__main__":
    main()
