
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"

files = [
    "KJSL_complaints_2025_11.csv",
    "KJSL_complaints_2025_12.csv",
]

columns_to_inspect = [
    "COMP_NO",
    "REG_DT",
    "CLOSE_DT",
    "COMP_TYPE",
    "ZONE",
    "STATUS",
    "SOURCE",
    "LOCALITY",
    "RESOLVED_DT",
]

for filename in files:
    path = RAW_DIR / filename
    df = pd.read_csv(path, dtype=str)

    print("\n" + "=" * 55)
    print(f"FILE: {filename}")
    print("=" * 55)
    print("Total rows:", len(df))
    print("Columns:", list(df.columns))

    available_columns = [
        col for col in columns_to_inspect if col in df.columns
    ]

    print("\nFirst five sample records (identifying details excluded):")
    print(df[available_columns].head().to_string(index=False))
