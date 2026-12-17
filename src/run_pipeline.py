
from pathlib import Path
import sys
import re
import pandas as pd
import duckdb

# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"
RAW_DIR = PROJECT_DIR / "data" / "raw"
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


# --------------------------------------------------
# 2. EXECUTE SQL FILES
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
# 3. LOAD ONE MONTH
# --------------------------------------------------

def load_month(filename):

    source_file = RAW_DIR / filename

    if not source_file.exists():
        raise FileNotFoundError(f"File not found: {source_file}")

    match = re.fullmatch(
        r"KJSL_complaints_(\d{4})_(\d{2})\.csv",
        filename
    )

    if not match:
        raise ValueError(f"Invalid monthly filename: {filename}")

    source_month = f"{match.group(1)}-{match.group(2)}"

    df = pd.read_csv(source_file, dtype=str)
    rows_read = len(df)

    required_columns = [
        "COMP_NO", "REG_DT", "CLOSE_DT", "COMP_TYPE",
        "ZONE", "STATUS", "SOURCE", "LOCALITY"
    ]

    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{filename} is missing columns: {missing_columns}"
        )

    # Remove identifying information before processing.
    df = df.drop(columns=["CONSUMER", "MOBILE"], errors="ignore")

    # RESOLVED_DT is not present in every monthly file.
    if "RESOLVED_DT" not in df.columns:
        df["RESOLVED_DT"] = None

    df["source_month"] = source_month
    df["source_file"] = filename

    # --------------------------------------------------
    # 4. VALIDATE DATES
    # --------------------------------------------------

    df["registration_parsed"] = pd.to_datetime(
        df["REG_DT"],
        dayfirst=True,
        format="mixed",
        errors="coerce"
    )

    df["closure_parsed"] = pd.to_datetime(
        df["CLOSE_DT"],
        dayfirst=True,
        format="mixed",
        errors="coerce"
    )

    # --------------------------------------------------
    # 5. IDENTIFY RECORDS TO SET ASIDE
    # --------------------------------------------------

    reasons = []

    for _, row in df.iterrows():

        reason = []

        if pd.isna(row["COMP_NO"]) or not str(row["COMP_NO"]).strip():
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
            and row["closure_parsed"] < row["registration_parsed"]
        ):
            reason.append("CLOSE_BEFORE_REG")

        if str(row["COMP_TYPE"]).strip().upper() == "TEST":
            reason.append("TEST_RECORD")

        reasons.append("|".join(reason))

    df["set_aside_reason"] = reasons

    # --------------------------------------------------
    # 6. CHECK DUPLICATES WITHIN THIS FILE
    # --------------------------------------------------

    valid_ids = df["COMP_NO"].fillna("").astype(str).str.strip()

    duplicate_ids = valid_ids[
        valid_ids.ne("") & valid_ids.duplicated(keep=False)
    ].unique()

    duplicate_mask = valid_ids.isin(duplicate_ids)

    for index in df.index[duplicate_mask]:

        current = df.at[index, "set_aside_reason"]

        if "DUPLICATE_REVIEW" not in current:
            df.at[index, "set_aside_reason"] = (
                current + "|DUPLICATE_REVIEW"
            ).strip("|")

    # --------------------------------------------------
    # 7. CONNECT TO DUCKDB
    # --------------------------------------------------

    con = duckdb.connect(str(DB_PATH))

    try:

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

        con.execute("""
            CREATE TABLE IF NOT EXISTS complaints_set_aside (
                complaint_id VARCHAR,
                source_month VARCHAR,
                source_file VARCHAR,
                set_aside_reason VARCHAR
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS load_run_log (
                run_id INTEGER,
                source_file VARCHAR,
                rows_read INTEGER,
                rows_loaded INTEGER,
                rows_set_aside INTEGER,
                run_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # --------------------------------------------------
        # 8. PREVENT RELOADING THE SAME FILE
        # --------------------------------------------------

        already_loaded = con.execute("""
            SELECT COUNT(*)
            FROM load_run_log
            WHERE source_file = ?
        """, [filename]).fetchone()[0]

        if already_loaded:
            print(f"SKIPPED: {filename} was already loaded.")
            return

        # --------------------------------------------------
        # 9. CHECK IDs ALREADY PROCESSED IN EARLIER MONTHS
        # --------------------------------------------------

        existing_ids = con.execute("""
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
            for row in existing_ids
            if row[0] is not None and str(row[0]).strip()
        }

        cross_month_duplicates = (
            valid_ids.ne("") & valid_ids.isin(existing_ids)
        )

        for index in df.index[cross_month_duplicates]:

            current = df.at[index, "set_aside_reason"]

            if "DUPLICATE_REVIEW" not in current:
                df.at[index, "set_aside_reason"] = (
                    current + "|DUPLICATE_REVIEW"
                ).strip("|")

        # --------------------------------------------------
        # 10. SPLIT LOADED AND SET-ASIDE RECORDS
        # --------------------------------------------------

        set_aside = df[df["set_aside_reason"] != ""].copy()
        loaded = df[df["set_aside_reason"] == ""].copy()

        rows_loaded = len(loaded)
        rows_set_aside = len(set_aside)

        loaded_output = pd.DataFrame({
            "complaint_id": loaded["COMP_NO"],
            "registration_date": loaded["REG_DT"],
            "closure_date": loaded["CLOSE_DT"],
            "complaint_type": loaded["COMP_TYPE"],
            "zone": loaded["ZONE"],
            "status": loaded["STATUS"],
            "source": loaded["SOURCE"],
            "locality": loaded["LOCALITY"],
            "resolved_date": loaded["RESOLVED_DT"],
            "source_month": loaded["source_month"],
            "source_file": loaded["source_file"]
        })

        set_aside_output = pd.DataFrame({
            "complaint_id": set_aside["COMP_NO"],
            "source_month": set_aside["source_month"],
            "source_file": set_aside["source_file"],
            "set_aside_reason": set_aside["set_aside_reason"]
        })

        # --------------------------------------------------
        # 11. SAVE EVERYTHING IN ONE TRANSACTION
        # --------------------------------------------------

        con.execute("BEGIN TRANSACTION")

        next_run_id = con.execute("""
            SELECT COALESCE(MAX(run_id), 0) + 1
            FROM load_run_log
        """).fetchall()[0][0]

        con.register("loaded_data", loaded_output)
        con.register("set_aside_data", set_aside_output)

        con.execute("""
            INSERT INTO complaints
            SELECT * FROM loaded_data
        """)

        con.execute("""
            INSERT INTO complaints_set_aside
            SELECT * FROM set_aside_data
        """)

        con.execute("""
            INSERT INTO load_run_log
            (run_id, source_file, rows_read, rows_loaded, rows_set_aside)
            VALUES (?, ?, ?, ?, ?)
        """, [
            next_run_id,
            filename,
            rows_read,
            rows_loaded,
            rows_set_aside
        ])

        con.execute("COMMIT")

        print(f"\nLOAD COMPLETE: {filename}")
        print("Rows read:", rows_read)
        print("Rows loaded:", rows_loaded)
        print("Rows set aside:", rows_set_aside)
        print(
            "Reconciliation:",
            rows_read == rows_loaded + rows_set_aside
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
# 12. MAIN EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    if len(sys.argv) < 2:
        print(
            "Usage: python src/run_pipeline.py "
            "file1.csv file2.csv ..."
        )
        sys.exit(1)

    for filename in sys.argv[1:]:
        load_month(filename)

    # Execute all SQL files after monthly loading.
    con = duckdb.connect(str(DB_PATH))

    try:
        run_sql_files(con)
    finally:
        con.close()

    print("\nPIPELINE COMPLETED SUCCESSFULLY.")
