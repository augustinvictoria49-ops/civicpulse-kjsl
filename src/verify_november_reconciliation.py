import duckdb
from pathlib import Path

# Connect to the existing CivicPulse database
project_folder = Path(__file__).resolve().parent.parent
database_path = project_folder / "data" / "civicpulse.duckdb"
raw_file = project_folder / "data" / "raw" / "KJSL_complaints_2025_11.csv"

con = duckdb.connect(str(database_path))

# Count all rows in the original November file
raw_count = con.execute("""
    SELECT COUNT(*)
    FROM read_csv_auto(?, header=true, all_varchar=true)
""", [str(raw_file)]).fetchone()[0]

# Count November complaints loaded into the main table
loaded_count = con.execute("""
    SELECT COUNT(*)
    FROM complaints
    WHERE source_month = '2025-11'
""").fetchone()[0]

# Count November complaint rows set aside
rejected_count = con.execute("""
    SELECT COUNT(*)
    FROM complaints_set_aside
    WHERE source_month = '2025-11'
""").fetchone()[0]

# Count November tanker service requests excluded from complaints
service_request_count = con.execute("""
    SELECT COUNT(*)
    FROM service_requests_excluded
    WHERE source_month = '2025-11'
""").fetchone()[0]

# Check three-way reconciliation
accounted_for = loaded_count + rejected_count + service_request_count

print("\nNOVEMBER DATA RECONCILIATION")
print("----------------------------")
print(f"Raw rows:                         {raw_count}")
print(f"Complaint rows loaded:            {loaded_count}")
print(f"Complaint rows set aside:         {rejected_count}")
print(f"Tanker service requests excluded: {service_request_count}")
print(f"Accounted for:                    {accounted_for}")

if raw_count == accounted_for:
    print("\nSUCCESS: All November source rows are accounted for.")
else:
    print("\nCHECK REQUIRED: The row counts do not reconcile.")
    print(f"Difference: {raw_count - accounted_for}")

con.close()
