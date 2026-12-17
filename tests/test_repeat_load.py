
from pathlib import Path
import sys
import tempfile
import duckdb

# Locate the project and pipeline
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "src"))

import run_pipeline as pipeline


def test_repeat_load():

    filename = "KJSL_complaints_2025_11.csv"

    # Create a temporary database for this test
    with tempfile.TemporaryDirectory() as temp_dir:

        test_db = Path(temp_dir) / "test_civicpulse.duckdb"

        # Make the real pipeline use the temporary database
        pipeline.DB_PATH = test_db

        # First load
        pipeline.load_month(filename)

        con = duckdb.connect(str(test_db))

        before = con.execute("""
            SELECT
                (SELECT COUNT(*) FROM complaints),
                (SELECT COUNT(*) FROM complaints_set_aside),
                (SELECT COUNT(*) FROM load_run_log)
        """).fetchone()

        con.close()

        # Second load of the same file
        pipeline.load_month(filename)

        con = duckdb.connect(str(test_db))

        after = con.execute("""
            SELECT
                (SELECT COUNT(*) FROM complaints),
                (SELECT COUNT(*) FROM complaints_set_aside),
                (SELECT COUNT(*) FROM load_run_log)
        """).fetchone()

        con.close()

        # Confirm that no additional records were created
        assert before == after, (
            f"Counts changed! Before: {before}, After: {after}"
        )

        print("\nSUCCESS: Repeated loading did not change row counts.")
        print("Before second load:", before)
        print("After second load:", after)


if __name__ == "__main__":
    test_repeat_load()
