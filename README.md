# CivicPulse – KJSL Complaint Analytics

CivicPulse is an individual data analytics project developed to help Kshipra Jal Seva Limited (KJSL), Ujjain, India, understand water-service complaint patterns and monitor complaint resolution performance.

**Reporting period:** November 2025 – October 2026  
**Main branch:** `main`  
**Dashboard:** [Open the live CivicPulse dashboard](https://civicpulse-kjsl-a6wcnnrdupuhqpnew38h4f.streamlit.app/)  
**Findings report:** [Read the final findings report](report/findings.md)

## Business question

Which zones miss the leak repair target most often, and is performance getting better or worse over the twelve-month period?

## Project objectives

- Load and organise twelve monthly complaint files.
- Validate records and retain rejected records with reason codes.
- Store complaint data in DuckDB and build SQL fact and dimension tables.
- Analyse complaint volumes, resolution times and target compliance.
- Compare leak repair performance by source zone label and registration month.
- Present the results in an interactive Streamlit dashboard and a findings report.

## Tools and technologies

Python, Pandas, DuckDB, SQL, Streamlit, Plotly, Parquet, Git and GitHub.

## Repository structure

```text
.
├── dashboard/
│   ├── app.py
│   ├── submission_exports/
│   └── dashboard_metrics.csv
├── docs/
├── report/
│   ├── charts/
│   └── findings.md
├── reports/
│   ├── design_document.md
│   └── week4_task3_check.md
├── sql/
├── src/
├── tests/
├── requirements.txt
└── README.md
```

The original monthly client files and DuckDB database are not committed to this repository. The raw files are excluded through `.gitignore`; obtain the authorised source files separately before attempting a full local rebuild.

## Current headline results

The final dashboard export records:

| Measure | Result |
|---|---:|
| Total complaints | 29,530 |
| Open backlog | 2,961 |
| Median resolution time | 50.12 hours |
| 90th-percentile resolution time | 216.89 hours |
| Resolved within target | **80.5%** |
| Met target | 1,679 of 2,085 eligible complaints |

The within-target percentage is based on eligible resolved complaints only. A further 24,484 resolved records were skipped during target assessment because they did not meet the calculation requirements. These skipped records are not counted as target successes or failures.

## Client-confirmed calculation rules

- The resolution endpoint is `RESOLVED`, not the automatic `CLOSED` status.
- Where `RESOLVED_DT` is missing before April 2026, the documented estimate is `CLOSE_DT` minus three days.
- From April 2026 onward, missing resolution dates remain missing.
- Leak repair targets are 48 working hours for complaints registered before 1 April 2026 and 24 working hours from that date.
- The applicable target is selected using the complaint registration date.
- Monday through Saturday are working days; Sunday is non-working.
- Source zone labels remain separate until the official locality-to-zone mapping is received and approved.
- Tanker requests are service requests, not consumer complaints, and are reported separately.

## Local setup

Use Python 3.11 or later and Git. The following commands are written for Windows PowerShell.

Create and activate a virtual environment, then install the dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create the raw-data folder and place the twelve authorised monthly CSV files there. Expected filenames follow this pattern:

`KJSL_complaints_YYYY_MM.csv`

Run the pipeline with the twelve filenames. For example:

```powershell
python src/run_pipeline.py `
  KJSL_complaints_2025_11.csv `
  KJSL_complaints_2025_12.csv `
  KJSL_complaints_2026_01.csv `
  KJSL_complaints_2026_02.csv `
  KJSL_complaints_2026_03.csv `
  KJSL_complaints_2026_04.csv `
  KJSL_complaints_2026_05.csv `
  KJSL_complaints_2026_06.csv `
  KJSL_complaints_2026_07.csv `
  KJSL_complaints_2026_08.csv `
  KJSL_complaints_2026_09.csv `
  KJSL_complaints_2026_10.csv
```

The pipeline reads the files from `data/raw/` and writes the DuckDB database to `data/civicpulse.duckdb` by default.

### Calendar dependency for a clean rebuild

The client-confirmed working-day rules are Monday through Saturday, with Sunday excluded. The working-time calculation also reads the `is_public_holiday` flag from `dim_calendar`.

The checked-in `sql/dim_calendar.sql` creates the date rows and weekday flags, but currently initializes `is_public_holiday` to `NULL`. The repository does not contain the source file or date list for the existing public-holiday flags. Therefore, the final holiday classifications used in the submitted dashboard export are not independently reproducible from the tracked files alone. A clean rebuild must restore the approved calendar flags before the target-compliance calculation is treated as a full reproduction of the submitted results. Do not infer or invent holiday dates.

## Export dashboard data

After the database and calendar values have been prepared, run:

```powershell
python src/export_dashboard_data.py `
  --output-path dashboard/submission_exports/dashboard_data.csv `
  --metrics-path dashboard/submission_exports/dashboard_metrics.csv `
  --zone-performance-path dashboard/submission_exports/dashboard_zone_leak_performance.csv `
  --monthly-leak-performance-path dashboard/submission_exports/dashboard_monthly_leak_performance.csv
```

## Run the dashboard

```powershell
streamlit run dashboard/app.py
```

The application reads the committed files in `dashboard/submission_exports/`. The live dashboard is also available at the link above.

## Run automated tests

Install the test runner and run the self-contained automated tests:

```powershell
python -m pip install pytest
python -m pytest -q tests/test_measures.py tests/test_tanker_and_resolution_validation.py
```

GitHub Actions runs this same test command automatically on pushes and pull requests targeting `main`. The month-order and repeat-load checks use the original monthly complaint files, which are excluded from the public repository; run those checks locally when the authorised source files are available.

## Reports and evidence

- [Final findings report](report/findings.md) – answers the business question, presents zone and monthly leak-repair findings, and gives three recommendations.
- [Data design document](reports/design_document.md) – documents the proposed data model, client rules, validation requirements and known implementation gaps.
- [Week 4 Task 3 privacy and rebuild check](reports/week4_task3_check.md) – records the privacy review, clean rebuild and test verification.
- [Older performance report](reports/performance_report.md) – retained for project history only; it is superseded by the final findings report.

## Known limitations

- The official locality-to-zone mapping is outstanding, so differently formatted zone labels are not combined.
- The separate tanker deployment log is outstanding; zone and late-repair analysis does not depend on it.
- Incident tables are present, but incident records and complaint-to-incident links are not populated; incident-level performance is therefore not reported.
- The clean-rebuild calendar dependency described above must be resolved to reproduce the public-holiday classifications used for the final target calculations.
