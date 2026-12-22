
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import duckdb

# Add the main project folder to Python's search path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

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
    with patch.object(pipeline, "DB_PATH", db_path):
        for filename in filenames:
            pipeline.load_month(filename)

    connection = duckdb.connect(str(db_path))

    counts = {
        "complaints": connection.execute(
            "SELECT COUNT(*) FROM complaints"
        ).fetchone()[0],
        "complaints_set_aside": connection.execute(
            "SELECT COUNT(*) FROM complaints_set_aside"
        ).fetchone()[0],
        "load_run_log": connection.execute(
            "SELECT COUNT(*) FROM load_run_log"
        ).fetchone()[0],
    }

    connection.close()
    return counts


def test_forward_and_reverse_loading_match():
    with TemporaryDirectory() as temp_dir:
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

        assert forward_counts == reverse_counts, (
            "Forward and reverse loading produced different counts."
        )

        assert forward_counts["load_run_log"] == 12

        print("\nSUCCESS: Forward and reverse loading match.")


if __name__ == "__main__":
    test_forward_and_reverse_loading_match()
