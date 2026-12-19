
from pathlib import Path
import sys

import duckdb
import pandas as pd
import streamlit as st

# Project locations
PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "civicpulse.duckdb"

# Shared measures module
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
    layout="wide",
)

st.title("CivicPulse - KJSL Complaint Performance Dashboard")
st.caption("Reporting period: November 2025 – October 2026")

if not DB_PATH.exists():
    st.error("CivicPulse database not found.")
    st.stop()


# Read complaint data
@st.cache_data
def load_data():
    connection = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        data = connection.execute("""
            SELECT
                f.complaint_id,
                f.registration_date,
                f.closure_date,
                f.resolved_date,
                f.status,
                COALESCE(c.category_name, 'Unallocated') AS category,
                COALESCE(z.zone_name, 'Unallocated') AS zone
            FROM fact_complaints f
            LEFT JOIN dim_category c
                ON f.category_id = c.category_id
            LEFT JOIN dim_zone z
                ON f.zone_id = z.zone_id
        """).df()
    finally:
        connection.close()

    formats = [
        "%d-%m-%Y %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%y %I:%M %p",
        "%d-%m-%Y %I:%M %p",
        "%d/%m/%Y %H:%M",
        "%d-%m-%Y",
        "%Y-%m-%d",
    ]

    original_dates = data["registration_date"].astype("string").str.strip()
    parsed_dates = pd.Series(
        pd.NaT, index=data.index, dtype="datetime64[ns]"
    )

    for date_format in formats:
        missing = parsed_dates.isna()
        parsed_dates.loc[missing] = pd.to_datetime(
            original_dates.loc[missing],
            format=date_format,
            errors="coerce",
        )

    data["date"] = parsed_dates.dt.normalize()
    data["status_clean"] = (
        data["status"].fillna("").str.strip().str.upper()
    )

    return data.dropna(subset=["date"]).copy()


try:
    data = load_data()

    if data.empty:
        st.error("No valid complaint registration dates were found.")
        st.stop()

    # Sidebar filters
    st.sidebar.header("Dashboard filters")

    minimum_date = data["date"].min().date()
    maximum_date = data["date"].max().date()

    date_range = st.sidebar.date_input(
        "Date range",
        value=(minimum_date, maximum_date),
        min_value=minimum_date,
        max_value=maximum_date,
    )

    if isinstance(date_range, (tuple, list)):
        if len(date_range) == 2:
            start_date, end_date = date_range
        elif len(date_range) == 1:
            start_date = end_date = date_range[0]
        else:
            start_date, end_date = minimum_date, maximum_date
    else:
        start_date = end_date = date_range

    all_categories = sorted(data["category"].unique())
    selected_categories = st.sidebar.multiselect(
        "Category",
        all_categories,
        default=all_categories,
    )

    all_zones = sorted(data["zone"].unique())
    selected_zones = st.sidebar.multiselect(
        "Area / Zone",
        all_zones,
        default=all_zones,
    )

    # Apply all three filters
    filtered = data[
        (data["date"].dt.date >= start_date)
        & (data["date"].dt.date <= end_date)
        & data["category"].isin(selected_categories)
        & data["zone"].isin(selected_zones)
    ].copy()

    st.info(
        "Preliminary results. Resolution rules and public-holiday "
        "treatment still require client confirmation."
    )

    # Overall shared performance measures
    st.subheader("Key Performance Measures")

    connection = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        volume = calculate_volume(connection)
        median = calculate_median_time_to_close(
            connection, "closure_date"
        )
        p90 = calculate_90th_percentile_time_to_close(
            connection, "closure_date"
        )
        backlog = calculate_open_backlog(connection)
        within_target = calculate_share_closed_within_allowed_time(
            connection, "closure_date"
        )
    finally:
        connection.close()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total complaints", f"{volume:,}")
    col2.metric(
        "Median time to close",
        f"{median:.2f} hours" if median is not None else "N/A",
    )
    col3.metric(
        "90th percentile time",
        f"{p90:.2f} hours" if p90 is not None else "N/A",
    )

    col4, col5 = st.columns(2)
    col4.metric("Open backlog", f"{backlog:,}")
    col5.metric(
        "Closed within target",
        f"{within_target['percentage']:.1f}%"
        if within_target["percentage"] is not None else "N/A",
    )

    st.caption(
        "Headline measures cover the full reporting period. "
        "The ranked table and daily chart respond to the filters."
    )

    st.divider()

    # Ranked zone table
    st.subheader("Ranked Zone Table")

    if filtered.empty:
        st.warning("No complaints match the selected filters.")
    else:
        ranked = (
            filtered.groupby("zone")
            .agg(
                total_complaints=("complaint_id", "nunique"),
                open_backlog=(
                    "status_clean",
                    lambda values: values.isin(
                        ["OPEN", "IN PROGRESS"]
                    ).sum(),
                ),
            )
            .reset_index()
            .sort_values(
                ["open_backlog", "total_complaints"],
                ascending=[False, False],
            )
        )

        ranked.insert(0, "Rank", range(1, len(ranked) + 1))
        ranked = ranked.rename(columns={"zone": "Area / Zone"})

        st.dataframe(
            ranked,
            use_container_width=True,
            hide_index=True,
        )

    st.divider()

    # Daily trend chart
    st.subheader("Daily Complaint Trend")

    if filtered.empty:
        st.warning("No daily data is available for these filters.")
    else:
        daily = (
            filtered.groupby("date")
            .agg(
                complaints_opened=("complaint_id", "nunique")
            )
            .reset_index()
            .sort_values("date")
        )

        st.write(
            f"Filtered complaints: {filtered['complaint_id'].nunique():,}"
        )
        st.write(f"Daily records: {len(daily):,}")

        st.line_chart(
            data=daily,
            x="date",
            y="complaints_opened",
            x_label="Date",
            y_label="Complaints opened",
        )

        with st.expander("View daily trend data"):
            st.dataframe(daily, use_container_width=True, hide_index=True)

    st.caption(
        "Only aggregate complaint figures are displayed. "
        "Customer names and phone numbers are excluded."
    )

except Exception as error:
    st.error(f"Dashboard could not load: {error}")
