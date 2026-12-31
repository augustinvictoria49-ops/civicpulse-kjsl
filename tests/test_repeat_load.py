from pathlib import Path
import tempfile
import duckdb

from src import run_pipeline as pipeline


def test_repeat_load():
    filename = "KJSL_complaints_2025_11.csv"

    with tempfile.TemporaryDirectory() as temp_dir:
        test_db = Path(temp_dir) / "test_civicpulse.duckdb"

        # First load into the temporary database
        pipeline.load_month(
            filename,
            db_path=test_db,
            raw_dir=pipeline.DEFAULT_RAW_DIR
        )

        con = duckdb.connect(str(test_db))
        try:
            before = con.execute("""
                SELECT
                    (SELECT COUNT(*) FROM complaints),
                    (SELECT COUNT(*) FROM complaints_set_aside),
                    (SELECT COUNT(*) FROM service_requests_excluded),
                    (SELECT COUNT(*) FROM load_run_log)
            """).fetchone()
        finally:
            con.close()

        # Load the same file again
        pipeline.load_month(
            filename,
            db_path=test_db,
            raw_dir=pipeline.DEFAULT_RAW_DIR
        )

        con = duckdb.connect(str(test_db))
        try:
            after = con.execute("""
                SELECT
                    (SELECT COUNT(*) FROM complaints),
                    (SELECT COUNT(*) FROM complaints_set_aside),
                    (SELECT COUNT(*) FROM service_requests_excluded),
                    (SELECT COUNT(*) FROM load_run_log)
            """).fetchone()
        finally:
            con.close()

        assert before == after, (
            f"Counts changed! Before: {before}, After: {after}"
        )

        print("\nSUCCESS: Repeated loading did not change row counts.")
        print("Before second load:", before)
        print("After second load:", after)


if __name__ == "__main__":
    test_repeat_load()
