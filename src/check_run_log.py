from pathlib import Path
import duckdb

project_dir = Path(__file__).resolve().parent.parent
db_path = project_dir / "data" / "civicpulse.duckdb"

con = duckdb.connect(str(db_path), read_only=True)

print("\nMONTHLY LOAD RUN LOG")
print("--------------------")

result = con.execute("""
    SELECT
        source_file,
        rows_read,
        rows_loaded,
        rows_set_aside,
        rows_service_requests_excluded,
        rows_read = (
            rows_loaded
            + rows_set_aside
            + rows_service_requests_excluded
        ) AS reconciles
    FROM load_run_log
    ORDER BY source_file
""").fetchall()

for row in result:
    print(row)

print("\nTotal months recorded:", len(result))

con.close()
