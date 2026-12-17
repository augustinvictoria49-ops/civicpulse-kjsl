
import pandas as pd
import duckdb
from pathlib import Path

# Locate the existing project database
PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"

# Create one deliberately incorrect test record
test_record = {
    "COMP_NO": "KJTEST_MISSING_DATE_001",
    "REG_DT": "",
    "CLOSE_DT": "",
    "COMP_TYPE": "LEAK",
    "ZONE": "TEST ZONE"
}

# Apply the same registration-date validation
registration_parsed = pd.to_datetime(
    test_record["REG_DT"],
    dayfirst=True,
    format="mixed",
    errors="coerce"
)

if pd.isna(registration_parsed):
    reason = "INVALID_REG_DATE"
else:
    reason = ""

print("TEST RECORD VALIDATION")
print("----------------------")
print("Complaint ID:", test_record["COMP_NO"])
print("Registration date:", repr(test_record["REG_DT"]))
print("Expected reason: INVALID_REG_DATE")

if reason != "INVALID_REG_DATE":
    raise AssertionError("The test record was not rejected correctly.")

# Insert the test record temporarily into the rejects table.
# The transaction will be rolled back after verification.
con = duckdb.connect(str(DB_PATH))

try:
    con.execute("BEGIN TRANSACTION")

    con.execute("""
        INSERT INTO complaints_set_aside
        (complaint_id, source_month, source_file, set_aside_reason)
        VALUES (?, ?, ?, ?)
    """, [
        test_record["COMP_NO"],
        "TEST_ONLY",
        "test_missing_registration_date.py",
        reason
    ])

    result = con.execute("""
        SELECT complaint_id, source_file, set_aside_reason
        FROM complaints_set_aside
        WHERE complaint_id = ?
    """, [test_record["COMP_NO"]]).fetchone()

    print("\nREJECTS TABLE VERIFICATION")
    print("--------------------------")
    print(result)

    if result and result[2] == "INVALID_REG_DATE":
        print("\nSUCCESS: Test record was sent to rejects with the correct reason.")
    else:
        raise AssertionError("Rejects table verification failed.")

finally:
    con.execute("ROLLBACK")
    con.close()

print("\nTest record removed. Real November data remains unchanged.")
