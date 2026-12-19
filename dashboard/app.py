
from pathlib import Path
import sys

import duckdb
import streamlit as st

# Locate the main project folder
PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"

# Import the five measures from the existing module
sys.path.insert(0, str(PROJECT_DIR / "src"))

from measures import (
    calculate_volume,
    calculate_median_time_to_close,
    calculate_90th_percentile_time_to_close,
    calculate_open_backlog,
    calculate_share_closed_within_allowed_time,
)


st.set_page_config(
    page_title="CivicPulse - KJSL Complaints",
    page_icon="📊",
    layout="wide"
)

st.title("CivicPulse - KJSL Complaints Dashboard")
st.caption("Complaint performance overview: November 2025 – October 2026")

if not DB_PATH.exists():
    st.error("Database not found. Please check the project data folder.")
    st.stop()

# Allow the user to choose the completion date used for calculations
end_date_column = st.selectbox(
    "Choose the completion date used for resolution calculations",
    ["closure_date", "resolved_date"],
    format_func=lambda value: (
        "Closure date" if value == "closure_date" else "Resolved date"
    )
)

st.info(
    "These are preliminary calculations. The official resolution endpoint "
    "and public-holiday treatment still require client confirmation."
)

try:
    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        volume = calculate_volume(con)
        median_time = calculate_median_time_to_close(
            con, end_date_column
        )
        p90_time = calculate_90th_percentile_time_to_close(
            con, end_date_column
        )
        backlog = calculate_open_backlog(con)
        within_target = calculate_share_closed_within_allowed_time(
            con, end_date_column
        )
    finally:
        con.close()

    st.subheader("Key Performance Measures")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total complaints", f"{volume:,}")
    col2.metric(
        "Median time to close",
        f"{median_time:.2f} hours" if median_time is not None else "N/A"
    )
    col3.metric(
        "90th percentile time",
        f"{p90_time:.2f} hours" if p90_time is not None else "N/A"
    )

    col4, col5 = st.columns(2)

    col4.metric("Open backlog", f"{backlog:,}")
    col5.metric(
        "Closed within target",
        (
            f"{within_target['percentage']:.1f}%"
            if within_target["percentage"] is not None
            else "N/A"
        )
    )

    st.subheader("Within-target calculation details")

    st.write(
        f"Complaints within target: "
        f"{within_target['within_target']:,}"
    )
    st.write(
        f"Eligible completed complaints: "
        f"{within_target['eligible']:,}"
    )

    st.caption(
        "Resolution times are preliminary calendar/working-time "
        "calculations. Public holidays are not yet excluded."
    )

except Exception as error:
    st.error(f"Dashboard could not load the measures: {error}")
