
import duckdb

con = duckdb.connect("data/civicpulse.duckdb")

result = con.execute("""
    SELECT
        COUNT(*) AS total_rejected,
        COUNT(*) FILTER (
            WHERE set_aside_reason IS NULL OR TRIM(set_aside_reason) = ''
        ) AS missing_reason,
        COUNT(*) FILTER (
            WHERE source_file IS NULL OR TRIM(source_file) = ''
        ) AS missing_source_file
    FROM complaints_set_aside
""").fetchall()

print("Final rejected-record verification:")
print(result)

con.close()
