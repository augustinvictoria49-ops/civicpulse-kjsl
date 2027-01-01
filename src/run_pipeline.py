from pathlib import Path
import argparse
import re

import duckdb
import pandas as pd


# --------------------------------------------------
# 1. PROJECT PATHS AND CLIENT RULES
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"
DEFAULT_RAW_DIR = PROJECT_DIR / "data" / "raw"
SQL_DIR = PROJECT_DIR / "sql"

SQL_FILES = [
    "dim_category.sql",
    "dim_zone.sql",
    "dim_calendar.sql",
    "fact_complaints.sql",
    "fact_targets.sql",
    "fact_incidents.sql",
    "bridge_incident_complaint.sql",
    "daily_complaint_summary.sql",
]

SEPTEMBER_2026_UTC_MONTH = "2026-09"
IST_OFFSET = pd.Timedelta(hours=5, minutes=30)
ESTIMATE_CUTOFF_MONTH = "2026-04"


# --------------------------------------------------
# 2. DATE HELPERS
# --------------------------------------------------

def parse_mixed_dates(values):
    """
    Parse mixed date formats safely.

    ISO dates (YYYY-MM-DD...) are parsed separately so that
    dayfirst=True cannot misinterpret their month and day.

    All other source formats use day-first parsing.
    """
    values = values.astype("string").str.strip()

    parsed = pd.Series(
        pd.NaT,
        index=values.index,
        dtype="datetime64[ns]"
    )

    iso_mask = values.str.match(
        r"^\d{4}-\d{2}-\d{2}T",
        na=False
    )

    if iso_mask.any():
        parsed.loc[iso_mask] = pd.to_datetime(
            values.loc[iso_mask],
            format="ISO8601",
            errors="coerce"
        )

    other_mask = ~iso_mask

    if other_mask.any():
        parsed.loc[other_mask] = pd.to_datetime(
            values.loc[other_mask],
            dayfirst=True,
            format="mixed",
            errors="coerce"
        )

    return parsed


def format_date(value):
    """Store dates in one consistent format."""
    if pd.isna(value):
        return None

    return value.strftime("%d-%m-%Y %H:%M")


def prepare_dates(df, source_month):
    """
    Apply the client's resolution-date rules.

    1. Use actual RESOLVED_DT when populated.
    2. Before April 2026, estimate missing resolution dates
       as CLOSE_DT minus three days.
    3. From April 2026 onward, leave missing dates missing.
    4. September 2026 timestamps are UTC and must be
       converted to IST by adding five hours and thirty minutes.
    """

    date_columns = {
        "REG_DT": "registration_parsed",
        "CLOSE_DT": "closure_parsed",
        "RESOLVED_DT": "resolved_parsed",
    }

    for source_col, parsed_col in date_columns.items():
        df[parsed_col] = parse_mixed_dates(df[source_col])

    # September 2026 timestamps are UTC.
    if source_month == SEPTEMBER_2026_UTC_MONTH:
        for parsed_col in date_columns.values():
            df[parsed_col] = df[parsed_col] + IST_OFFSET

    df["resolved_date_source"] = "MISSING"

    # Preserve actual resolution dates.
    actual_resolution = df["resolved_parsed"].notna()

    df.loc[
        actual_resolution,
        "resolved_date_source"
    ] = "ACTUAL"

    # Estimate only missing historical resolution dates
    # before April 2026.
    historical_missing = (
        (source_month < ESTIMATE_CUTOFF_MONTH)
        & df["resolved_parsed"].isna()
        & df["closure_parsed"].notna()
    )

    df.loc[
        historical_missing,
        "resolved_parsed"
    ] = (
        df.loc[
            historical_missing,
            "closure_parsed"
        ] - pd.Timedelta(days=3)
    )

    df.loc[
        historical_missing,
        "resolved_date_source"
    ] = "ESTIMATED"

    df["registration_date"] = (
        df["registration_parsed"].map(format_date)
    )

    df["closure_date"] = (
        df["closure_parsed"].map(format_date)
    )

    df["resolved_date"] = (
        df["resolved_parsed"].map(format_date)
    )

    return df


# --------------------------------------------------
# 3. DATABASE TABLES
# --------------------------------------------------

def ensure_tables(con):

    con.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            complaint_id VARCHAR,
            registration_date VARCHAR,
            closure_date VARCHAR,
            complaint_type VARCHAR,
            zone VARCHAR,
            status VARCHAR,
            source VARCHAR,
            locality VARCHAR,
            resolved_date VARCHAR,
            source_month VARCHAR,
            source_file VARCHAR
        )
    """)

    # Add the new column safely to an existing database.
    con.execute("""
        ALTER TABLE complaints
        ADD COLUMN IF NOT EXISTS resolved_date_source VARCHAR
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS complaints_set_aside (
            complaint_id VARCHAR,
            source_month VARCHAR,
            source_file VARCHAR,
            set_aside_reason VARCHAR
        )
    """)

    # Keep valid tanker service requests separate from complaint rejects.
    con.execute("""
        CREATE TABLE IF NOT EXISTS service_requests_excluded (
            source_comp_no VARCHAR,
            source_row_number INTEGER,
            request_type VARCHAR,
            registration_date VARCHAR,
            zone VARCHAR,
            status VARCHAR,
            source VARCHAR,
            locality VARCHAR,
            source_month VARCHAR,
            source_file VARCHAR
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS load_run_log (
            run_id INTEGER,
            source_file VARCHAR,
            rows_read INTEGER,
            rows_loaded INTEGER,
            rows_set_aside INTEGER,
            rows_service_requests_excluded INTEGER DEFAULT 0,
            run_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Add the field safely when opening an existing project database.
    con.execute("""
        ALTER TABLE load_run_log
        ADD COLUMN IF NOT EXISTS rows_service_requests_excluded INTEGER DEFAULT 0
    """)


# --------------------------------------------------
# 4. SQL FILE EXECUTION
# --------------------------------------------------

def run_sql_files(con):

    for filename in SQL_FILES:

        sql_path = SQL_DIR / filename

        if not sql_path.exists():
            raise FileNotFoundError(
                f"SQL file not found: {sql_path}"
            )

        sql = sql_path.read_text(encoding="utf-8")

        con.execute(sql)

        print(f"SQL EXECUTED: {filename}")


# --------------------------------------------------
# 5. LOAD ONE MONTH
# --------------------------------------------------

def load_month(
    filename,
    db_path=DEFAULT_DB_PATH,
    raw_dir=DEFAULT_RAW_DIR
):

    source_file = raw_dir / filename

    if not source_file.exists():
        raise FileNotFoundError(
            f"File not found: {source_file}"
        )

    match = re.fullmatch(
        r"KJSL_complaints_(\d{4})_(\d{2})\.csv",
        filename
    )

    if not match:
        raise ValueError(
            f"Invalid monthly filename: {filename}"
        )

    source_month = (
        f"{match.group(1)}-{match.group(2)}"
    )

    # Read source data as text.
    df = pd.read_csv(
        source_file,
        dtype=str,
        keep_default_na=True
    )

    rows_read = len(df)
    # One-based row number within the source data (header excluded).
    df["source_row_number"] = range(1, rows_read + 1)

    required_columns = [
        "COMP_NO",
        "REG_DT",
        "CLOSE_DT",
        "COMP_TYPE",
        "ZONE",
        "STATUS",
        "SOURCE",
        "LOCALITY",
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{filename} is missing columns: {missing_columns}"
        )

    if "RESOLVED_DT" not in df.columns:
        df["RESOLVED_DT"] = None

    # Remove personal identifiers before processing.
    df = df.drop(
        columns=["CONSUMER", "MOBILE"],
        errors="ignore"
    )

    df["source_month"] = source_month
    df["source_file"] = filename

    # Apply the date rules.
    df = prepare_dates(df, source_month)

    # Tanker requests are service requests, not complaints.
    # Classify them before complaint validation and duplicate checks.
    tanker_mask = (
        df["COMP_TYPE"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
        .eq("TANKER REQUEST")
    )
    tanker_requests = df.loc[tanker_mask].copy()
    complaint_rows = df.loc[~tanker_mask].copy()


    # --------------------------------------------------
    # 6. VALIDATION REASONS
    # --------------------------------------------------

    reasons = []

    for _, row in complaint_rows.iterrows():

        reason = []

        complaint_id = row["COMP_NO"]

        if (
            pd.isna(complaint_id)
            or not str(complaint_id).strip()
        ):
            reason.append("MISSING_COMP_NO")

        if pd.isna(row["registration_parsed"]):
            reason.append("INVALID_REG_DATE")

        if (
            pd.notna(row["CLOSE_DT"])
            and str(row["CLOSE_DT"]).strip()
            and pd.isna(row["closure_parsed"])
        ):
            reason.append("INVALID_CLOSE_DATE")

        if (
            pd.notna(row["registration_parsed"])
            and pd.notna(row["closure_parsed"])
            and row["closure_parsed"]
            < row["registration_parsed"]
        ):
            reason.append("CLOSE_BEFORE_REG")

        # Apply this data-error check to actual source resolution dates.
        # Historical estimates are assessed separately in performance measures.
        if (
            row["resolved_date_source"] == "ACTUAL"
            and pd.notna(row["registration_parsed"])
            and pd.notna(row["resolved_parsed"])
            and row["resolved_parsed"] < row["registration_parsed"]
        ):
            reason.append("RESOLVED_BEFORE_REG")

        if (
            pd.notna(row["COMP_TYPE"])
            and str(row["COMP_TYPE"]).strip().upper() == "TEST"
        ):
            reason.append("TEST_RECORD")

        reasons.append("|".join(reason))

    complaint_rows["set_aside_reason"] = reasons


    # --------------------------------------------------
    # 7. DATABASE CONNECTION
    # --------------------------------------------------

    db_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    con = duckdb.connect(str(db_path))

    try:

        ensure_tables(con)

        # Prevent reloading a file already processed.
        already_loaded = con.execute("""
            SELECT COUNT(*)
            FROM load_run_log
            WHERE source_file = ?
        """, [filename]).fetchone()[0]

        if already_loaded:
            print(
                f"SKIPPED: {filename} was already loaded."
            )
            return

        # Retrieve IDs already processed.
        existing_rows = con.execute("""
            SELECT complaint_id
            FROM complaints
            WHERE complaint_id IS NOT NULL

            UNION

            SELECT complaint_id
            FROM complaints_set_aside
            WHERE complaint_id IS NOT NULL
        """).fetchall()

        existing_ids = {
            str(row[0]).strip()
            for row in existing_rows
            if (
                row[0] is not None
                and str(row[0]).strip()
            )
        }

        ids = (
            complaint_rows["COMP_NO"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        # Detect duplicates inside the current file.
        within_file_duplicates = (
            ids.ne("")
            & ids.duplicated(keep=False)
        )

        # Detect duplicates from earlier files.
        cross_file_duplicates = (
            ids.ne("")
            & ids.isin(existing_ids)
        )

        duplicate_mask = (
            within_file_duplicates
            | cross_file_duplicates
        )

        for index in complaint_rows.index[duplicate_mask]:

            current = complaint_rows.at[index, "set_aside_reason"]

            if "DUPLICATE_REVIEW" not in current.split("|"):

                complaint_rows.at[index, "set_aside_reason"] = (
                    f"{current}|DUPLICATE_REVIEW".strip("|")
                )


        # --------------------------------------------------
        # 8. SEPARATE VALID AND REJECTED RECORDS
        # --------------------------------------------------

        set_aside = complaint_rows[
            complaint_rows["set_aside_reason"] != ""
        ].copy()

        loaded = complaint_rows[
            complaint_rows["set_aside_reason"] == ""
        ].copy()

        tanker_output = tanker_requests[[
            "COMP_NO",
            "source_row_number",
            "COMP_TYPE",
            "registration_date",
            "ZONE",
            "STATUS",
            "SOURCE",
            "LOCALITY",
            "source_month",
            "source_file",
        ]].copy()

        tanker_output.columns = [
            "source_comp_no",
            "source_row_number",
            "request_type",
            "registration_date",
            "zone",
            "status",
            "source",
            "locality",
            "source_month",
            "source_file",
        ]

        loaded_output = loaded[[
            "COMP_NO",
            "registration_date",
            "closure_date",
            "COMP_TYPE",
            "ZONE",
            "STATUS",
            "SOURCE",
            "LOCALITY",
            "resolved_date",
            "source_month",
            "source_file",
            "resolved_date_source",
        ]].copy()

        loaded_output.columns = [
            "complaint_id",
            "registration_date",
            "closure_date",
            "complaint_type",
            "zone",
            "status",
            "source",
            "locality",
            "resolved_date",
            "source_month",
            "source_file",
            "resolved_date_source",
        ]

        set_aside_output = set_aside[[
            "COMP_NO",
            "source_month",
            "source_file",
            "set_aside_reason",
        ]].copy()

        set_aside_output.columns = [
            "complaint_id",
            "source_month",
            "source_file",
            "set_aside_reason",
        ]

        rows_loaded = len(loaded_output)
        rows_set_aside = len(set_aside_output)
        rows_service_requests_excluded = len(tanker_output)

        if rows_read != rows_loaded + rows_set_aside + rows_service_requests_excluded:
            raise RuntimeError(
                "Source-row reconciliation failed: "
                f"{rows_read} read != {rows_loaded} loaded + "
                f"{rows_set_aside} set aside + "
                f"{rows_service_requests_excluded} service requests excluded."
            )


        # --------------------------------------------------
        # 9. SAVE EVERYTHING IN ONE TRANSACTION
        # --------------------------------------------------

        con.execute("BEGIN TRANSACTION")

        next_run_id = con.execute("""
            SELECT COALESCE(MAX(run_id), 0) + 1
            FROM load_run_log
        """).fetchall()[0][0]

        con.register(
            "loaded_data",
            loaded_output
        )

        con.register(
            "set_aside_data",
            set_aside_output
        )

        con.register(
            "tanker_requests_data",
            tanker_output
        )

        con.execute("""
            INSERT INTO complaints (
                complaint_id,
                registration_date,
                closure_date,
                complaint_type,
                zone,
                status,
                source,
                locality,
                resolved_date,
                source_month,
                source_file,
                resolved_date_source
            )
            SELECT
                complaint_id,
                registration_date,
                closure_date,
                complaint_type,
                zone,
                status,
                source,
                locality,
                resolved_date,
                source_month,
                source_file,
                resolved_date_source
            FROM loaded_data
        """)

        con.execute("""
            INSERT INTO complaints_set_aside (
                complaint_id,
                source_month,
                source_file,
                set_aside_reason
            )
            SELECT
                complaint_id,
                source_month,
                source_file,
                set_aside_reason
            FROM set_aside_data
        """)

        con.execute("""
            INSERT INTO service_requests_excluded (
                source_comp_no,
                source_row_number,
                request_type,
                registration_date,
                zone,
                status,
                source,
                locality,
                source_month,
                source_file
            )
            SELECT
                source_comp_no,
                source_row_number,
                request_type,
                registration_date,
                zone,
                status,
                source,
                locality,
                source_month,
                source_file
            FROM tanker_requests_data
        """)

        con.execute("""
            INSERT INTO load_run_log (
                run_id,
                source_file,
                rows_read,
                rows_loaded,
                rows_set_aside,
                rows_service_requests_excluded
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, [
            next_run_id,
            filename,
            rows_read,
            rows_loaded,
            rows_set_aside,
            rows_service_requests_excluded,
        ])

        con.execute("COMMIT")

        print(f"\nLOAD COMPLETE: {filename}")
        print("Rows read:", rows_read)
        print("Rows loaded:", rows_loaded)
        print("Rows set aside:", rows_set_aside)
        print("Tanker service requests excluded:", rows_service_requests_excluded)

        print(
            "Actual resolution dates:",
            int(
                (
                    loaded["resolved_date_source"]
                    == "ACTUAL"
                ).sum()
            )
        )

        print(
            "Estimated resolution dates:",
            int(
                (
                    loaded["resolved_date_source"]
                    == "ESTIMATED"
                ).sum()
            )
        )

        print(
            "Missing resolution dates:",
            int(
                (
                    loaded["resolved_date_source"]
                    == "MISSING"
                ).sum()
            )
        )

        print(
            "Reconciliation:",
            rows_read == (
                rows_loaded
                + rows_set_aside
                + rows_service_requests_excluded
            )
        )

    except Exception:

        try:
            con.execute("ROLLBACK")
        except Exception:
            pass

        raise

    finally:
        con.close()


# --------------------------------------------------
# 10. MAIN EXECUTION
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Load KJSL monthly complaint files into DuckDB."
        )
    )

    parser.add_argument(
        "files",
        nargs="+",
        help=(
            "Monthly CSV filenames, e.g. "
            "KJSL_complaints_2025_11.csv"
        ),
    )

    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=(
            "DuckDB file path. Use a separate path for testing."
        ),
    )

    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help=(
            "Folder containing the original monthly CSV files."
        ),
    )

    parser.add_argument(
        "--skip-sql",
        action="store_true",
        help=(
            "Load source files without running downstream SQL."
        ),
    )

    args = parser.parse_args()

    for filename in args.files:

        load_month(
            filename,
            db_path=args.db_path,
            raw_dir=args.raw_dir,
        )

    if not args.skip_sql:

        con = duckdb.connect(str(args.db_path))

        try:
            run_sql_files(con)
        finally:
            con.close()

    print("\nPIPELINE COMPLETED.")


if __name__ == "__main__":
    main()