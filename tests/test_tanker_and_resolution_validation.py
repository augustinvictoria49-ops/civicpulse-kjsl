import duckdb
import pandas as pd

from src import run_pipeline as pipeline


def test_tanker_requests_are_separate_and_invalid_resolution_order_is_set_aside(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()

    source_file = raw_dir / "KJSL_complaints_2026_04.csv"
    source = pd.DataFrame(
        [
            {
                "COMP_NO": "C-001",
                "REG_DT": "02-04-2026 10:00",
                "CLOSE_DT": "05-04-2026 10:00",
                "RESOLVED_DT": "01-04-2026 16:00",
                "COMP_TYPE": "LEAKAGE",
                "ZONE": "ZONE 1",
                "STATUS": "RESOLVED",
                "SOURCE": "CALL",
                "LOCALITY": "LOCALITY A",
                "CONSUMER": "Private Name",
                "MOBILE": "0000000000",
            },
            {
                "COMP_NO": "C-002",
                "REG_DT": "02-04-2026 10:00",
                "CLOSE_DT": "05-04-2026 10:00",
                "RESOLVED_DT": "02-04-2026 12:00",
                "COMP_TYPE": "LEAKAGE",
                "ZONE": "ZONE 2",
                "STATUS": "RESOLVED",
                "SOURCE": "CALL",
                "LOCALITY": "LOCALITY B",
                "CONSUMER": "Private Name",
                "MOBILE": "0000000000",
            },
            {
                "COMP_NO": "T-001",
                "REG_DT": "02-04-2026 11:00",
                "CLOSE_DT": "",
                "RESOLVED_DT": "",
                "COMP_TYPE": "  tanker request ",
                "ZONE": "ZONE 3",
                "STATUS": "OPEN",
                "SOURCE": "CALL",
                "LOCALITY": "LOCALITY C",
                "CONSUMER": "Private Name",
                "MOBILE": "0000000000",
            },
        ]
    )
    source.to_csv(source_file, index=False)

    db_path = tmp_path / "test_civicpulse.duckdb"
    pipeline.load_month(
        source_file.name,
        db_path=db_path,
        raw_dir=raw_dir,
    )

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        complaints = con.execute(
            "SELECT complaint_id FROM complaints ORDER BY complaint_id"
        ).fetchall()
        set_aside = con.execute(
            """
            SELECT complaint_id, set_aside_reason
            FROM complaints_set_aside
            """
        ).fetchall()
        tanker_rows = con.execute(
            """
            SELECT source_comp_no, request_type, source_row_number
            FROM service_requests_excluded
            """
        ).fetchall()
        run_log = con.execute(
            """
            SELECT
                rows_read,
                rows_loaded,
                rows_set_aside,
                rows_service_requests_excluded
            FROM load_run_log
            """
        ).fetchone()
        tanker_columns = [
            row[1]
            for row in con.execute(
                "PRAGMA table_info('service_requests_excluded')"
            ).fetchall()
        ]
    finally:
        con.close()

    assert complaints == [("C-002",)]
    assert set_aside == [("C-001", "RESOLVED_BEFORE_REG")]
    assert tanker_rows == [("T-001", "  tanker request ", 3)]
    assert run_log == (3, 1, 1, 1)

    # The separate service-request table must not retain customer PII.
    assert "CONSUMER" not in tanker_columns
    assert "MOBILE" not in tanker_columns

    # Every source row is accounted for exactly once.
    assert run_log[0] == sum(run_log[1:])

def test_historical_estimated_resolution_before_registration_is_not_set_aside(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()

    source_file = raw_dir / "KJSL_complaints_2025_11.csv"

    source = pd.DataFrame([
        {
            "COMP_NO": "C-EST-001",
            "REG_DT": "10-11-2025 09:00",
            "CLOSE_DT": "10-11-2025 16:58",
            "RESOLVED_DT": "",
            "COMP_TYPE": "LEAKAGE",
            "ZONE": "ZONE 1",
            "STATUS": "RESOLVED",
            "SOURCE": "CALL",
            "LOCALITY": "LOCALITY A",
        }
    ])

    source.to_csv(source_file, index=False)

    db_path = tmp_path / "test_estimated_resolution.duckdb"

    pipeline.load_month(
        source_file.name,
        db_path=db_path,
        raw_dir=raw_dir,
    )

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        loaded = con.execute("""
            SELECT complaint_id, resolved_date, resolved_date_source
            FROM complaints
        """).fetchall()

        set_aside_count = con.execute("""
            SELECT COUNT(*) FROM complaints_set_aside
        """).fetchone()[0]
    finally:
        con.close()

    assert loaded == [
        ("C-EST-001", "07-11-2025 16:58", "ESTIMATED")
    ]
    assert set_aside_count == 0