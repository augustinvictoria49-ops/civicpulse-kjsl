
import unittest
import duckdb

from src.measures import (
    calculate_volume,
    calculate_median_time_to_resolve,
    calculate_90th_percentile_time_to_resolve,
    calculate_open_backlog,
    calculate_share_resolved_within_allowed_time,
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
                target_time_basis VARCHAR,
                effective_from DATE,
                effective_to DATE
            )
        """)

        self.con.execute("""
            INSERT INTO fact_targets VALUES
            (1, 24, '24X7', DATE '2025-01-01', NULL)
        """)

        self.con.execute("""
            CREATE TABLE dim_calendar (
                calendar_date DATE,
                is_working_day BOOLEAN,
                is_public_holiday BOOLEAN
            )
        """)

    def tearDown(self):
        self.con.close()

    def test_volume(self):
        self.assertEqual(calculate_volume(self.con), 5)

    def test_median_resolution_time(self):
        result = calculate_median_time_to_resolve(self.con)
        self.assertAlmostEqual(result, 48.0)

    def test_90th_percentile_resolution_time(self):
        result = calculate_90th_percentile_time_to_resolve(self.con)
        self.assertAlmostEqual(result, 67.2)

    def test_open_backlog(self):
        self.assertEqual(calculate_open_backlog(self.con), 2)

    def test_resolved_within_target(self):
        result = calculate_share_resolved_within_allowed_time(self.con)

        self.assertEqual(result["within_target"], 1)
        self.assertEqual(result["eligible"], 3)
        self.assertAlmostEqual(
            result["percentage"], 33.333333, places=4
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
