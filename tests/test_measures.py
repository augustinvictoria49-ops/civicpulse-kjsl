
import sys
from pathlib import Path
import unittest

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.measures import (
    calculate_volume,
    calculate_median_time_to_close,
    calculate_90th_percentile_time_to_close,
    calculate_open_backlog,
    calculate_share_closed_within_allowed_time,
)


class TestMeasures(unittest.TestCase):

    def setUp(self):
        self.con = duckdb.connect(":memory:")

        self.con.execute("""
            CREATE TABLE fact_complaints (
                complaint_id VARCHAR,
                registration_date VARCHAR,
                closure_date VARCHAR,
                resolved_date VARCHAR,
                category_id INTEGER,
                status VARCHAR
            )
        """)

        self.con.execute("""
            INSERT INTO fact_complaints VALUES
            ('C1', '01-11-2025 10:00', '02-11-2025 10:00',
             '02-11-2025 10:00', 1, 'CLOSED'),
            ('C2', '01-11-2025 10:00', '03-11-2025 10:00',
             '03-11-2025 10:00', 1, 'CLOSED'),
            ('C3', '01-11-2025 10:00', '04-11-2025 10:00',
             '04-11-2025 10:00', 1, 'RESOLVED'),
            ('C4', '01-11-2025 10:00', NULL, NULL, 1, 'OPEN'),
            ('C5', '01-11-2025 10:00', NULL, NULL, 1, 'IN PROGRESS')
        """)

        self.con.execute("""
            CREATE TABLE fact_targets (
                category_id INTEGER,
                target_duration INTEGER,
                target_time_basis VARCHAR
            )
        """)

        self.con.execute("""
            INSERT INTO fact_targets VALUES (1, 24, '24X7')
        """)

        self.con.execute("""
            CREATE TABLE dim_calendar (
                calendar_date DATE,
                is_working_day BOOLEAN
            )
        """)

    def tearDown(self):
        self.con.close()

    def test_volume(self):
        self.assertEqual(calculate_volume(self.con), 5)

    def test_median_time(self):
        result = calculate_median_time_to_close(
            self.con, "closure_date"
        )
        self.assertAlmostEqual(result, 48.0)

    def test_90th_percentile(self):
        result = calculate_90th_percentile_time_to_close(
            self.con, "closure_date"
        )
        self.assertAlmostEqual(result, 67.2)

    def test_open_backlog(self):
        self.assertEqual(calculate_open_backlog(self.con), 2)

    def test_within_target(self):
        result = calculate_share_closed_within_allowed_time(
            self.con, "closure_date"
        )

        self.assertEqual(result["within_target"], 1)
        self.assertEqual(result["eligible"], 3)
        self.assertAlmostEqual(result["percentage"], 33.333333, places=4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
