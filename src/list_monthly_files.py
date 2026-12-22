
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"

monthly_files = [
    "KJSL_complaints_2025_11.csv",
    "KJSL_complaints_2025_12.csv",
    "KJSL_complaints_2026_01.csv",
    "KJSL_complaints_2026_02.csv",
    "KJSL_complaints_2026_03.csv",
    "KJSL_complaints_2026_04.csv",
    "KJSL_complaints_2026_05.csv",
    "KJSL_complaints_2026_06.csv",
    "KJSL_complaints_2026_07.csv",
    "KJSL_complaints_2026_08.csv",
    "KJSL_complaints_2026_09.csv",
    "KJSL_complaints_2026_10.csv",
]

print("MONTHLY FILE CHECK")
print("------------------")

for filename in monthly_files:
    file_path = RAW_DIR / filename
    status = "FOUND" if file_path.exists() else "MISSING"
    print(f"{filename}: {status}")

print("------------------")
print(f"Total files listed: {len(monthly_files)}")
print(f"Files found: {sum((RAW_DIR / name).exists() for name in monthly_files)}")
