import tempfile
from pathlib import Path

import duckdb

from src import run_pipeline as pipeline


RAW_FILES = [
    "KJSL_complaints_2025_11.csv",
    "KJSL_complaints_2025_12.csv",
    "KJSL_complaints_2026_01.csv",
    "KJSL_complaints_2026_02.csv",
    "KJSL_complaints_2026_03.csv",
    "KJSL_complaints_2026_04.csv",
    "KJSL_complaints_2026_05.csv",
    "KJSL_complaints_2026_06.csv",
    "KJSL_complaints_2026_07.csv",
    "KJSL_complaints_2026_08.csv",
    "KJSL_complaints_2026_09.csv",
    "KJSL_complaints_2026_10.csv",
]


def load_in_order(db_path, filenames):
    for filename in filenames:
        pipeline.load_month(
            filename,
            db_path=db_path,
            raw_dir=pipeline.DEFAULT_RAW_DIR
        )

    connection = duckdb.connect(str(db_path))
    try:
        counts = {
            "complaints": connection.execute(
                "SELECT COUNT(*) FROM complaints"
            ).fetchone()[0],
            "complaints_set_aside": connection.execute(
                "SELECT COUNT(*) FROM complaints_set_aside"
            ).fetchone()[0],
            "service_requests_excluded": connection.execute(
                "SELECT COUNT(*) FROM service_requests_excluded"
            ).fetchone()[0],
            "load_run_log": connection.execute(
                "SELECT COUNT(*) FROM load_run_log"
            ).fetchone()[0],
        }
    finally:
        connection.close()

    return counts


def test_forward_and_reverse_loading_match():
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        forward_counts = load_in_order(
            temp_path / "forward.duckdb",
            RAW_FILES
        )

        reverse_counts = load_in_order(
            temp_path / "reverse.duckdb",
            list(reversed(RAW_FILES))
        )

        print("\nFORWARD LOADING:", forward_counts)
        print("REVERSE LOADING:", reverse_counts)

        assert forward_counts == reverse_counts
        assert forward_counts["load_run_log"] == 12

        print("\nSUCCESS: Forward and reverse loading match.")


if __name__ == "__main__":
    test_forward_and_reverse_loading_match()
