
from pathlib import Path
import tempfile
import pandas as pd
import duckdb


def prepare_data(source_file):
    df = pd.read_csv(source_file, dtype=str, keep_default_na=False)

    rows_read = len(df)

    df = df.drop(columns=["CONSUMER", "MOBILE"], errors="ignore")

    df["source_month"] = "2025-11"
    df["source_file"] = source_file.name

    registration = pd.to_datetime(
        df["REG_DT"], dayfirst=True, format="mixed", errors="coerce"
    )

    closure = pd.to_datetime(
        df["CLOSE_DT"], dayfirst=True, format="mixed", errors="coerce"
    )

    reasons = []

    for i, row in df.iterrows():
        reason = []

        if not str(row["COMP_NO"]).strip():
            reason.append("MISSING_COMP_NO")

        if pd.isna(registration.iloc[i]):
            reason.append("INVALID_REG_DATE")

        if (
            str(row["CLOSE_DT"]).strip()
            and pd.isna(closure.iloc[i])
        ):
            reason.append("INVALID_CLOSE_DATE")

        if (
            pd.notna(registration.iloc[i])
            and pd.notna(closure.iloc[i])
            and closure.iloc[i] < registration.iloc[i]
        ):
            reason.append("CLOSE_BEFORE_REG")

        if str(row["COMP_TYPE"]).strip().upper() == "TEST":
            reason.append("TEST_RECORD")

        reasons.append("|".join(reason))

    df["set_aside_reason"] = reasons

    ids = df["COMP_NO"].astype(str).str.strip()
    duplicate_ids = ids[ids.ne("") & ids.duplicated(keep=False)].unique()

    for i in df.index[ids.isin(duplicate_ids)]:
        current = df.at[i, "set_aside_reason"]
        df.at[i, "set_aside_reason"] = (
            current + "|DUPLICATE_REVIEW"
        ).strip("|")

    rejected = df[df["set_aside_reason"] != ""].copy()
    loaded = df[df["set_aside_reason"] == ""].copy()

    return loaded, rejected, rows_read


def load_month(con, source_file):
    already_loaded = con.execute("""
        SELECT COUNT(*) FROM load_run_log WHERE source_file = ?
    """, [source_file.name]).fetchone()[0]

    if already_loaded:
        return "ALREADY LOADED"

    loaded, rejected, rows_read = prepare_data(source_file)

    con.execute("BEGIN TRANSACTION")

    try:
        con.register("loaded_data", loaded)
        con.register("rejected_data", rejected)

        con.execute("""
            INSERT INTO complaints
            SELECT COMP_NO, REG_DT, CLOSE_DT, COMP_TYPE,
                   ZONE, STATUS, SOURCE, LOCALITY, RESOLVED_DT,
                   source_month, source_file
            FROM loaded_data
        """)

        con.execute("""
            INSERT INTO complaints_set_aside
            SELECT COMP_NO, source_month, source_file, set_aside_reason
            FROM rejected_data
        """)

        run_id = con.execute("""
            SELECT COALESCE(MAX(run_id), 0) + 1
            FROM load_run_log
        """).fetchone()[0]

        con.execute("""
            INSERT INTO load_run_log
            (run_id, source_file, rows_read, rows_loaded, rows_set_aside)
            VALUES (?, ?, ?, ?, ?)
        """, [
            run_id, source_file.name, rows_read,
            len(loaded), len(rejected)
        ])

        con.execute("COMMIT")
        return "LOADED"

    except Exception:
        con.execute("ROLLBACK")
        raise

    finally:
        con.unregister("loaded_data")
        con.unregister("rejected_data")


def test_repeat_load():
    project_dir = Path(__file__).resolve().parent.parent
    source_file = (
        project_dir / "data" / "raw" / "KJSL_complaints_2025_11.csv"
    )

    assert source_file.exists(), "November source file not found."

    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "repeat_load_test.duckdb"
        con = duckdb.connect(str(db_path))

        try:
            con.execute("""
                CREATE TABLE complaints (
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
                CREATE TABLE complaints_set_aside (
                    complaint_id VARCHAR,
                    source_month VARCHAR,
                    source_file VARCHAR,
                    set_aside_reason VARCHAR
                )
            """)

            con.execute("""
                CREATE TABLE load_run_log (
                    run_id INTEGER,
                    source_file VARCHAR,
                    rows_read INTEGER,
                    rows_loaded INTEGER,
                    rows_set_aside INTEGER
                )
            """)

            first_result = load_month(con, source_file)

            first_loaded = con.execute(
                "SELECT COUNT(*) FROM complaints"
            ).fetchone()[0]

            first_rejected = con.execute(
                "SELECT COUNT(*) FROM complaints_set_aside"
            ).fetchone()[0]

            second_result = load_month(con, source_file)

            second_loaded = con.execute(
                "SELECT COUNT(*) FROM complaints"
            ).fetchone()[0]

            second_rejected = con.execute(
                "SELECT COUNT(*) FROM complaints_set_aside"
            ).fetchone()[0]

            print("First load:", first_result)
            print("Second load:", second_result)
            print("First loaded rows:", first_loaded)
            print("Second loaded rows:", second_loaded)
            print("First rejected rows:", first_rejected)
            print("Second rejected rows:", second_rejected)

            assert first_loaded == second_loaded
            assert first_rejected == second_rejected
            assert second_result == "ALREADY LOADED"

            print("\nSUCCESS: Repeat-load test passed.")

        finally:
            con.close()


if __name__ == "__main__":
    test_repeat_load()
