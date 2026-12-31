# CivicPulse – Individual Data Analytics Project

## Project Overview

CivicPulse is a data analytics project focused on analysing water service complaints for Kshipra Jal Seva Limited (KJSL), Ujjain, India.

The project aims to understand complaint patterns, monitor service resolution performance, and identify zones that frequently miss their repair targets.

## Business Question

Which zones miss the leak repair target most often, and is performance getting better or worse over the twelve-month period?

## Project Objectives

- Load and organise monthly complaint records.
- Validate and clean the complaint data.
- Identify data quality issues.
- Analyse complaint volumes and resolution times.
- Measure performance against applicable service targets.
- Build an interactive dashboard.
- Present findings and practical recommendations.

## Tools and Technologies

- Python
- Pandas
- DuckDB
- SQL
- Pandera (dependency included; pipeline integration is being reviewed)
- Parquet / PyArrow (declared dependency and format support)
- Streamlit
- Docker
- Git and GitHub

## Project Structure

```text
CivicPulse_Individual/
├── data/
│   ├── raw/                 # Original monthly CSV files (not committed)
│   └── civicpulse.duckdb    # Local DuckDB database (not committed)
├── src/
├── sql/
├── reports/
├── dashboard/
├── Dockerfile
├── requirements.txt
└── README.md
```

## Project Status

The twelve-month analysis, findings report, and Streamlit dashboard have been prepared. The pipeline and documentation are undergoing final implementation checks. Raw monthly complaint files and the local DuckDB database remain outside version control.

## Setup Instructions

### Requirements

- Python 3.11 or higher
- Git
- Docker Desktop (for the container option)

### Install Dependencies Locally

Create and activate a virtual environment in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the required packages:

```powershell
python -m pip install -r requirements.txt
```

### Run the Pipeline Locally

The monthly filenames must be supplied to the pipeline. For example:

```powershell
python src/run_pipeline.py KJSL_complaints_2025_11.csv
```

To load all twelve monthly files, provide all twelve filenames:

```powershell
python src/run_pipeline.py KJSL_complaints_2025_11.csv KJSL_complaints_2025_12.csv KJSL_complaints_2026_01.csv KJSL_complaints_2026_02.csv KJSL_complaints_2026_03.csv KJSL_complaints_2026_04.csv KJSL_complaints_2026_05.csv KJSL_complaints_2026_06.csv KJSL_complaints_2026_07.csv KJSL_complaints_2026_08.csv KJSL_complaints_2026_09.csv KJSL_complaints_2026_10.csv
```

The source files are expected in `data/raw/` by default. Do not commit the original monthly files or the local database.

### Run with Docker

Build the pipeline image from the repository root:

```powershell
docker build -t civicpulse-kjsl .
```

The container needs access to the local `data/` folder so it can read `data/raw/` and persist the DuckDB database. In PowerShell, run:

```powershell
$dataPath = (Resolve-Path .\data).Path
docker run --rm --mount "type=bind,source=$dataPath,target=/app/data" civicpulse-kjsl KJSL_complaints_2025_11.csv KJSL_complaints_2025_12.csv KJSL_complaints_2026_01.csv KJSL_complaints_2026_02.csv KJSL_complaints_2026_03.csv KJSL_complaints_2026_04.csv KJSL_complaints_2026_05.csv KJSL_complaints_2026_06.csv KJSL_complaints_2026_07.csv KJSL_complaints_2026_08.csv KJSL_complaints_2026_09.csv KJSL_complaints_2026_10.csv
```

This Dockerfile runs the data-loading pipeline. It does not start the Streamlit dashboard. The Docker build and container run should be tested on the project machine before Docker execution is marked as verified.

### Run the Streamlit Dashboard Locally

```powershell
streamlit run dashboard/app.py
```
