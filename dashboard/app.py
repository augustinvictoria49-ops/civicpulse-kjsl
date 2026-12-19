
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = Path(__file__).resolve().parent / "dashboard_data.csv"
METRICS_PATH = Path(__file__).resolve().parent / "dashboard_metrics.csv"

st.set_page_config(
    page_title="CivicPulse - KJSL Complaints",
    page_icon="📊",
    layout="wide",
)

st.title("CivicPulse - KJSL Complaint Performance Dashboard")
st.caption("Reporting period: November 2025 – October 2026")

if not DATA_PATH.exists():
    st.error("Dashboard data file not found.")
    st.stop()

if not METRICS_PATH.exists():
    st.error("Dashboard metrics file not found.")
    st.stop()


@st.cache_data
def load_data():
    data = pd.read_csv(DATA_PATH)

    required_columns = {
        "date", "category", "zone",
        "total_complaints", "open_backlog",
    }

    missing = required_columns - set(data.columns)
    if missing:
        raise ValueError(f"Missing dashboard columns: {missing}")

    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["category"] = data["category"].fillna("Unallocated").astype(str)
    data["zone"] = data["zone"].fillna("Unallocated").astype(str)

    for column in ["total_complaints", "open_backlog"]:
        data[column] = pd.to_numeric(
            data[column], errors="coerce"
        ).fillna(0)

    return data.dropna(subset=["date"]).copy()


@st.cache_data
def load_metrics():
    metrics = pd.read_csv(METRICS_PATH)

    required = {
        "total_complaints",
        "median_time_to_close",
        "p90_time_to_close",
        "open_backlog",
        "closed_within_target",
        "median_time_to_resolve",
        "p90_time_to_resolve",
        "resolved_within_target",
    }

    missing = required - set(metrics.columns)
    if missing:
        raise ValueError(f"Missing metric columns: {missing}")

    if metrics.empty:
        raise ValueError("The metrics file contains no data.")

    return metrics.iloc[0]


try:
    data = load_data()
    metrics = load_metrics()

    if data.empty:
        st.error("No valid dashboard records were found.")
        st.stop()

    # Overall complaint summary
    st.subheader("Overall Complaint Summary")

    col1, col2 = st.columns(2)

    col1.metric(
        "Total Complaints",
        f"{int(metrics['total_complaints']):,}",
    )

    col2.metric(
        "Open Backlog",
        f"{int(metrics['open_backlog']):,}",
    )

    st.divider()

    # Closure date performance
    st.subheader("Closure Date Performance")
    st.caption("Measures based on the complaint closure date.")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Median Time to Close",
        f"{float(metrics['median_time_to_close']):.2f} hrs",
    )

    col2.metric(
        "90th Percentile Time to Close",
        f"{float(metrics['p90_time_to_close']):.2f} hrs",
    )

    col3.metric(
        "Closed Within Target",
        f"{float(metrics['closed_within_target']):.1f}%",
    )

    st.divider()

    # Resolved date performance
    st.subheader("Resolved Date Performance")
    st.caption("Measures based on the complaint resolved date.")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Median Time to Resolve",
        f"{float(metrics['median_time_to_resolve']):.2f} hrs",
    )

    col2.metric(
        "90th Percentile Time to Resolve",
        f"{float(metrics['p90_time_to_resolve']):.2f} hrs",
    )

    col3.metric(
        "Resolved Within Target",
        f"{float(metrics['resolved_within_target']):.1f}%",
    )

    st.info(
        "Preliminary results. Resolution rules and public-holiday "
        "treatment still require client confirmation."
    )

    st.divider()

    # Dashboard filters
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

    categories = sorted(data["category"].unique())

    selected_categories = st.sidebar.multiselect(
        "Category", categories, default=categories
    )

    zones = sorted(data["zone"].unique())

    selected_zones = st.sidebar.multiselect(
        "Area / Zone", zones, default=zones
    )

    filtered = data[
        (data["date"].dt.date >= start_date)
        & (data["date"].dt.date <= end_date)
        & data["category"].isin(selected_categories)
        & data["zone"].isin(selected_zones)
    ].copy()

    # Filtered summary
    st.subheader("Dashboard Summary")

    if filtered.empty:
        st.warning("No complaints match the selected filters.")
    else:
        total = int(filtered["total_complaints"].sum())
        area_count = filtered["zone"].nunique()

        col1, col2 = st.columns(2)

        col1.metric("Total complaints in selection", f"{total:,}")
        col2.metric("Areas / Zones", f"{area_count:,}")

    st.divider()

    # Ranked area / zone table
    st.subheader("Ranked Area / Zone Table")

    if not filtered.empty:
        daily_zone_backlog = (
            filtered.groupby(["date", "zone"], as_index=False)
            ["open_backlog"].sum()
        )

        average_backlog = (
            daily_zone_backlog.groupby("zone")["open_backlog"]
            .mean()
            .rename("average_daily_open_backlog")
        )

        ranked = (
            filtered.groupby("zone")["total_complaints"]
            .sum()
            .rename("total_complaints")
            .to_frame()
            .join(average_backlog)
            .reset_index()
            .sort_values(
                ["average_daily_open_backlog", "total_complaints"],
                ascending=[False, False],
            )
        )

        ranked.insert(0, "Rank", range(1, len(ranked) + 1))
        ranked = ranked.rename(columns={"zone": "Area / Zone"})

        ranked["average_daily_open_backlog"] = (
            ranked["average_daily_open_backlog"].round(1)
        )

        st.dataframe(
            ranked,
            use_container_width=True,
            hide_index=True,
        )

    st.divider()

    # Daily complaint trend
    st.subheader("Daily Complaint Trend")

    if not filtered.empty:
        daily = (
            filtered.groupby("date", as_index=False)
            ["total_complaints"].sum()
            .sort_values("date")
        )

        daily = daily.rename(
            columns={"total_complaints": "complaints_opened"}
        )

        st.line_chart(
            daily.set_index("date")["complaints_opened"]
        )

        with st.expander("View daily trend data"):
            st.dataframe(
                daily,
                use_container_width=True,
                hide_index=True,
            )
    else:
        st.warning("No daily trend data is available.")

    st.caption(
        "Only aggregate complaint figures are displayed. "
        "Customer names, phone numbers and complaint IDs are excluded."
    )

except Exception as error:
    st.error(f"Dashboard could not load: {error}")
