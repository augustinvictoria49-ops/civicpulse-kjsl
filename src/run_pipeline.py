
from pathlib import Path
from datetime import datetime
import pandas as pd
import duckdb

# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"
SOURCE_FILE = PROJECT_DIR / "data" / "raw" / "KJSL_complaints_2025_11.csv"

# --------------------------------------------------
# 2. READ THE NOVEMBER FILE
# --------------------------------------------------

df = pd.read_csv(SOURCE_FILE, dtype=str)

rows_read = len(df)

# Exclude tanker requests: these are service requests, not complaints.
type_normalized = (
    df["COMP_TYPE"]
    .fillna("")
    .astype(str)
    .str.strip()
    .str.upper()
)

tanker_mask = type_normalized.eq("TANKER REQUEST")
rows_tanker_excluded = int(tanker_mask.sum())

df = df.loc[~tanker_mask].copy()

print(f"Tanker requests excluded from complaints: {rows_tanker_excluded}")

# Remove customer-identifying information from processing
df = df.drop(columns=["CONSUMER", "MOBILE"], errors="ignore")

# Keep the original source values and add source information
df["source_month"] = "2025-11"
df["source_file"] = SOURCE_FILE.name

# --------------------------------------------------
# 3. VALIDATE DATES
# --------------------------------------------------

df["registration_parsed"] = pd.to_datetime(
    df["REG_DT"], dayfirst=True, format="mixed", errors="coerce"
)

df["closure_parsed"] = pd.to_datetime(
    df["CLOSE_DT"], dayfirst=True, format="mixed", errors="coerce"
)

# --------------------------------------------------
# 4. IDENTIFY RECORDS TO SET ASIDE
# --------------------------------------------------

reasons = []

for index, row in df.iterrows():
    reason = []

    if pd.isna(row["COMP_NO"]) or not str(row["COMP_NO"]).strip():
        reason.append("MISSING_COMP_NO")

    if pd.isna(row["registration_parsed"]):
        reason.append("INVALID_REG_DATE")

    if (
        pd.notna(row["CLOSE_DT"])
        and str(row["CLOSE_DT"]).strip()
        and pd.isna(row["closure_parsed"])
    ):
        reason.append("INVALID_CLOSE_DATE")

    if (
        pd.notna(row["registration_parsed"])
        and pd.notna(row["closure_parsed"])
        and row["closure_parsed"] < row["registration_parsed"]
    ):
        reason.append("CLOSE_BEFORE_REG")

    if str(row["COMP_TYPE"]).strip().upper() == "TEST":
        reason.append("TEST_RECORD")

    reasons.append("|".join(reason))

df["set_aside_reason"] = reasons

# Conservatively set aside every row belonging to a repeated
# complaint number until duplicate records have been reviewed.
valid_ids = df["COMP_NO"].fillna("").astype(str).str.strip()
duplicate_ids = valid_ids[
    valid_ids.ne("") & valid_ids.duplicated(keep=False)
].unique()

duplicate_mask = valid_ids.isin(duplicate_ids)

for index in df.index[duplicate_mask]:
    current = df.at[index, "set_aside_reason"]
    if "DUPLICATE_REVIEW" not in current:
        df.at[index, "set_aside_reason"] = (
            current + "|DUPLICATE_REVIEW"
        ).strip("|")

# --------------------------------------------------
# 5. SPLIT LOADED AND SET-ASIDE RECORDS
# --------------------------------------------------

set_aside = df[df["set_aside_reason"] != ""].copy()
loaded = df[df["set_aside_reason"] == ""].copy()

rows_loaded = len(loaded)
rows_set_aside = len(set_aside)

# --------------------------------------------------
# 6. CONNECT TO DUCKDB
# --------------------------------------------------

con = duckdb.connect(str(DB_PATH))

# Create a table for loaded complaints
con.execute("""
CREATE TABLE IF NOT EXISTS complaints (
    complaint_id VARCHAR,
    registration_date VARCHAR,
    closure_date VARCHAR,
    complaint_type VARCHAR,
    zone VARCHAR,
    status VARCHAR,
    source VARCHAR,
    locality VARCHAR,
    resolved_date VARCHAR,
    source_month VARCHAR,
    source_file VARCHAR
)
""")

# Create a table for records set aside
con.execute("""
CREATE TABLE IF NOT EXISTS complaints_set_aside (
    complaint_id VARCHAR,
    source_month VARCHAR,
    source_file VARCHAR,
    set_aside_reason VARCHAR
)
""")

# Create the run log
con.execute("""
CREATE TABLE IF NOT EXISTS load_run_log (
    run_id INTEGER,
    source_file VARCHAR,
    rows_read INTEGER,
    rows_loaded INTEGER,
    rows_set_aside INTEGER,
    run_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# --------------------------------------------------
# 7. LOAD RECORDS
# --------------------------------------------------

loaded_output = pd.DataFrame({
    "complaint_id": loaded["COMP_NO"],
    "registration_date": loaded["REG_DT"],
    "closure_date": loaded["CLOSE_DT"],
    "complaint_type": loaded["COMP_TYPE"],
    "zone": loaded["ZONE"],
    "status": loaded["STATUS"],
    "source": loaded["SOURCE"],
    "locality": loaded["LOCALITY"],
    "resolved_date": loaded["RESOLVED_DT"],
    "source_month": loaded["source_month"],
    "source_file": loaded["source_file"]
})

set_aside_output = pd.DataFrame({
    "complaint_id": set_aside["COMP_NO"],
    "source_month": set_aside["source_month"],
    "source_file": set_aside["source_file"],
    "set_aside_reason": set_aside["set_aside_reason"]
})

# Use a transaction so a failed load does not leave partial results
try:
    con.execute("BEGIN TRANSACTION")

    # Prevent loading the same November file twice
    already_loaded = con.execute("""
        SELECT COUNT(*)
        FROM load_run_log
        WHERE source_file = ?
    """, [SOURCE_FILE.name]).fetchall()[0][0]

    if already_loaded:
        raise ValueError(
            "This file has already been loaded. "
            "No duplicate load was performed."
        )

    next_run_id = con.execute("""
        SELECT COALESCE(MAX(run_id), 0) + 1
        FROM load_run_log
    """).fetchall()[0][0]

    con.register("loaded_data", loaded_output)
    con.register("set_aside_data", set_aside_output)

    con.execute("""
        INSERT INTO complaints
        SELECT * FROM loaded_data
    """)

    con.execute("""
        INSERT INTO complaints_set_aside
        SELECT * FROM set_aside_data
    """)

    con.execute("""
        INSERT INTO load_run_log
        (run_id, source_file, rows_read, rows_loaded, rows_set_aside)
        VALUES (?, ?, ?, ?, ?)
    """, [
        next_run_id,
        SOURCE_FILE.name,
        rows_read,
        rows_loaded,
        rows_set_aside
    ])

    con.execute("COMMIT")

except Exception:
    con.execute("ROLLBACK")
    raise

finally:
    con.close()


# --------------------------------------------------
# 8. DISPLAY RECONCILIATION
# --------------------------------------------------

print("\nNOVEMBER DATA LOAD COMPLETE")
print("---------------------------")
print("Rows read:", rows_read)
print("Rows loaded:", rows_loaded)
print("Rows set aside:", rows_set_aside)
print("Tanker requests excluded:", rows_tanker_excluded)

reconciliation_passed = (
    rows_read == rows_loaded + rows_set_aside + rows_tanker_excluded
)

print("Reconciliation:", reconciliation_passed)

if not reconciliation_passed:
    raise ValueError(
        "Reconciliation failed: source rows do not equal "
        "loaded complaints + set-aside complaints + excluded tanker requests."
    )

print("Duplicate complaint numbers requiring review:", len(duplicate_ids))
print("Database:", DB_PATH)
