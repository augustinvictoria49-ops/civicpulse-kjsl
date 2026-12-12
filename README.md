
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
- Parquet
- Streamlit
- SQL
- Git and GitHub

## Project Structure
```text
CivicPulse_Individual/
│
├── data/
│   ├── raw/
│   └── processed/
├── notebooks/
├── src/
├── reports/
├── dashboard/
├── README.md
└── requirements.txt
```

## Project Status
Currently setting up the development environment and preparing the data foundation.

## Setup Instructions

### Requirements
- Python 3.11 or higher
- Docker Desktop
- Git

### Install Dependencies

Activate the virtual environment:

```powershell
.venv\Scripts\Activate.ps1

Install the required Python packages:

```powershell
pip install -r requirements.txt
```

### Run the Pipeline

Run the pipeline locally:

```powershell
python src/run_pipeline.py
```

Alternatively, on Windows, run:

```powershell
.\run.bat
```

### Run with Docker

Build the Docker image:

```powershell
docker build -t civicpulse-kjsl .
```

Run the Docker container:

```powershell
docker run --rm civicpulse-kjsl
```