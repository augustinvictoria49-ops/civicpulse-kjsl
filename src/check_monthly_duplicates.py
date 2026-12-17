
from pathlib import Path
import pandas as pd

RAW_FOLDER = Path("data/raw")

monthly_files = sorted(
    file for file in RAW_FOLDER.glob("KJSL_complaints_*.csv")
    if "targets" not in file.name.lower()
)

all_records = []

for file in monthly_files:
    df = pd.read_csv(
        file,
        dtype={"COMP_NO": "string"}
    )

    if "COMP_NO" not in df.columns:
        print(f"Missing COMP_NO column: {file.name}")
        continue

    ids = df["COMP_NO"].dropna().str.strip()

    print(f"{file.name}: {len(ids)} complaint numbers")

    for complaint_id in ids:
        all_records.append({
            "complaint_id": complaint_id,
            "source_file": file.name
        })

records = pd.DataFrame(all_records)

duplicate_ids = records[
    records.duplicated(
        subset=["complaint_id"],
        keep=False
    )
]

# Check whether duplicates occur within one file
file_counts = (
    duplicate_ids.groupby("complaint_id")["source_file"]
    .nunique()
)

within_file = duplicate_ids[
    duplicate_ids["complaint_id"].isin(
        file_counts[file_counts == 1].index
    )
]

across_files = duplicate_ids[
    duplicate_ids["complaint_id"].isin(
        file_counts[file_counts > 1].index
    )
]

print("\n--- DETAILED DUPLICATE CHECK ---")
print(f"Duplicate groups: {duplicate_ids['complaint_id'].nunique()}")
print(f"Duplicate rows within one file: {len(within_file)}")
print(f"Duplicate rows appearing across files: {len(across_files)}")
print(f"IDs appearing in multiple files: {(file_counts > 1).sum()}")
