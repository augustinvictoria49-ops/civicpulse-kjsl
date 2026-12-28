
from pathlib import Path

import pandas as pd
import streamlit as st

# ---------------------------------------------------------
# FILE PATHS
# ---------------------------------------------------------
PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_DIR / "dashboard" / "submission_exports" / "dashboard_data.csv"
METRICS_PATH = PROJECT_DIR / "dashboard" / "submission_exports" / "dashboard_metrics.csv"
ZONE_LEAK_PATH = PROJECT_DIR / "dashboard" / "submission_exports" / "dashboard_zone_leak_performance.csv"
MONTHLY_LEAK_PATH = PROJECT_DIR / "dashboard" / "submission_exports" / "dashboard_monthly_leak_performance.csv"

# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------
st.set_page_config(
    page_title="CivicPulse - KJSL Complaints",
    page_icon="📊",
    layout="wide",
)

st.title("CivicPulse - KJSL Complaint Performance Dashboard")
st.caption("Reporting period: November 2025 – October 2026")

# ---------------------------------------------------------
# CHECK REQUIRED FILES
# ---------------------------------------------------------
if not DATA_PATH.exists():
    st.error(f"Dashboard data file not found: {DATA_PATH}")
    st.stop()

if not METRICS_PATH.exists():
    st.error(f"Dashboard metrics file not found: {METRICS_PATH}")
    st.stop()

# ---------------------------------------------------------
# LOAD DASHBOARD DATA
# ---------------------------------------------------------
@st.cache_data
def load_data():
    data = pd.read_csv(DATA_PATH)

    required_columns = {
        "date",
        "category",
        "zone",
        "total_complaints",
        "open_backlog",
    }

    missing = required_columns - set(data.columns)

    if missing:
        raise ValueError(f"Missing dashboard data columns: {missing}")

    data["date"] = pd.to_datetime(data["date"], errors="coerce")

    data["category"] = (
        data["category"].fillna("Unallocated").astype(str)
    )

    data["zone"] = (
        data["zone"].fillna("Unallocated").astype(str)
    )

    for column in ["total_complaints", "open_backlog"]:
        data[column] = pd.to_numeric(
            data[column],
            errors="coerce"
        ).fillna(0)

    return data.dropna(subset=["date"]).copy()


# ---------------------------------------------------------
# LOAD OVERALL METRICS
# ---------------------------------------------------------
@st.cache_data
def load_metrics():
    metrics = pd.read_csv(METRICS_PATH)

    required_columns = {
        "total_complaints",
        "median_time_to_resolve",
        "p90_time_to_resolve",
        "open_backlog",
        "resolved_within_target",
    }

    missing = required_columns - set(metrics.columns)

    if missing:
        raise ValueError(f"Missing metric columns: {missing}")

    if metrics.empty:
        raise ValueError("The metrics file contains no data.")

    return metrics.iloc[0]


# ---------------------------------------------------------
# LOAD LEAKAGE PERFORMANCE EXPORTS
# ---------------------------------------------------------
@st.cache_data
def load_zone_leak_performance():
    if not ZONE_LEAK_PATH.exists():
        return pd.DataFrame()

    return pd.read_csv(ZONE_LEAK_PATH)


@st.cache_data
def load_monthly_leak_performance():
    if not MONTHLY_LEAK_PATH.exists():
        return pd.DataFrame()

    monthly = pd.read_csv(MONTHLY_LEAK_PATH)

    if "month" in monthly.columns:
        monthly["month"] = pd.to_datetime(
            monthly["month"],
            errors="coerce"
        )

        monthly = monthly.dropna(
            subset=["month"]
        ).sort_values("month")

    return monthly


# ---------------------------------------------------------
# SAFE METRIC FORMATTING
# ---------------------------------------------------------
def format_number(value, decimal_places=0):
    if pd.isna(value):
        return "N/A"

    return f"{float(value):,.{decimal_places}f}"


def format_hours(value):
    if pd.isna(value):
        return "N/A"

    return f"{float(value):,.2f} hrs"


def format_percentage(value):
    if pd.isna(value):
        return "N/A"

    return f"{float(value):,.1f}%"


# ---------------------------------------------------------
# MAIN DASHBOARD
# ---------------------------------------------------------
try:

    data = load_data()
    metrics = load_metrics()

    zone_leak = load_zone_leak_performance()
    monthly_leak = load_monthly_leak_performance()

    if data.empty:
        st.error("No valid dashboard records were found.")
        st.stop()

    # -----------------------------------------------------
    # OVERALL COMPLAINT SUMMARY
    # -----------------------------------------------------

    st.subheader("Overall Complaint Summary")

    col1, col2 = st.columns(2)

    col1.metric(
        "Total Complaints",
        format_number(metrics["total_complaints"])
    )

    col2.metric(
        "Open Backlog",
        format_number(metrics["open_backlog"])
    )

    st.divider()

    # -----------------------------------------------------
    # RESOLUTION PERFORMANCE
    # -----------------------------------------------------

    st.subheader("Resolution Performance")

    st.caption(
        "Resolution is measured using RESOLVED_DT or the "
        "documented estimated resolution date where applicable. "
        "CLOSE_DT is not treated as the resolution endpoint."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Median Time to Resolve",
        format_hours(metrics["median_time_to_resolve"])
    )

    col2.metric(
        "90th Percentile Time to Resolve",
        format_hours(metrics["p90_time_to_resolve"])
    )

    col3.metric(
        "Resolved Within Target",
        format_percentage(metrics["resolved_within_target"])
    )

    st.info(
        "Target-compliance results use the approved leakage targets: "
        "48 working hours for complaints registered before 1 April 2026 "
        "and 24 working hours from 1 April 2026. "
        "Historical estimated resolution dates are identified separately. "
        "Records with invalid date order are excluded from target assessment. "
        "Working-time calculations follow the client-provided working-day and holiday calendar."
    )

    st.divider()

    # -----------------------------------------------------
    # DASHBOARD FILTERS
    # -----------------------------------------------------

    st.sidebar.header("Dashboard Filters")

    minimum_date = data["date"].min().date()
    maximum_date = data["date"].max().date()

    date_range = st.sidebar.date_input(
        "Date Range",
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
            start_date = minimum_date
            end_date = maximum_date

    else:
        start_date = end_date = date_range

    categories = sorted(data["category"].unique())

    selected_categories = st.sidebar.multiselect(
        "Category",
        categories,
        default=categories,
    )

    zones = sorted(data["zone"].unique())

    selected_zones = st.sidebar.multiselect(
        "Area / Zone",
        zones,
        default=zones,
    )

    # -----------------------------------------------------
    # APPLY FILTERS
    # -----------------------------------------------------

    filtered = data[
        (data["date"].dt.date >= start_date)
        & (data["date"].dt.date <= end_date)
        & data["category"].isin(selected_categories)
        & data["zone"].isin(selected_zones)
    ].copy()

    # -----------------------------------------------------
    # FILTERED SUMMARY
    # -----------------------------------------------------

    st.subheader("Dashboard Summary")

    if filtered.empty:

        st.warning(
            "No complaints match the selected filters."
        )

    else:

        total = int(
            filtered["total_complaints"].sum()
        )

        area_count = filtered["zone"].nunique()

        col1, col2 = st.columns(2)

        col1.metric(
            "Total Complaints in Selection",
            f"{total:,}",
        )

        col2.metric(
            "Areas / Zones",
            f"{area_count:,}",
        )

    st.divider()

    # -----------------------------------------------------
    # Area / Zone Complaint and Backlog Summary
    # -----------------------------------------------------

    st.subheader("Area / Zone Complaint and Backlog Summary (Ranked by Backlog)")

    if not filtered.empty:

        daily_zone_backlog = (
            filtered.groupby(
                ["date", "zone"],
                as_index=False
            )["open_backlog"].sum()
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
                [
                    "average_daily_open_backlog",
                    "total_complaints",
                ],
                ascending=[False, False],
            )
        )


        ranked.insert(
            0,
            "Backlog Rank",
            range(1, len(ranked) + 1)
        )

        ranked["average_daily_open_backlog"] = (
            ranked["average_daily_open_backlog"].round(1)
        )

        ranked = ranked.rename(
            columns={
                "zone": "Area / Zone",
                "total_complaints": "Total Complaints",
                "average_daily_open_backlog": "Average Daily Open Backlog",
            }
        )

        st.dataframe(
            ranked,
            use_container_width=True,
            hide_index=True,
        )

    st.divider()

    # -----------------------------------------------------
    # DAILY COMPLAINT TREND
    # -----------------------------------------------------

    st.subheader("Daily Complaint Trend")

    if not filtered.empty:

        daily = (
            filtered.groupby(
                "date",
                as_index=False
            )["total_complaints"]
            .sum()
            .sort_values("date")
        )

        daily = daily.rename(
            columns={
                "total_complaints": "complaints_opened"
            }
        )

        st.line_chart(
            daily.set_index("date")["complaints_opened"]
        )

        with st.expander("View Daily Trend Data"):

            st.dataframe(
                daily,
                use_container_width=True,
                hide_index=True,
            )

    else:

        st.warning(
            "No daily trend data is available."
        )

    st.divider()


    # -----------------------------------------------------
    # LEAKAGE PERFORMANCE BY ZONE
    # -----------------------------------------------------

    st.subheader("Leakage Repair Performance by Zone")

    st.caption(
        "Provisional diagnostic results. Zone labels are shown as "
        "supplied and have not been combined. Performance rates "
        "apply only to complaints eligible for target assessment."
    )

    if zone_leak.empty:

        st.info(
            "Zone leakage performance export is not available yet."
        )

    else:

        zone_required = {
            "zone",
            "resolved_leak_complaints",
            "eligible",
            "met_target",
            "missed_target",
            "skipped",
            "miss_rate",
            "invalid_date_order",
        }

        missing = zone_required - set(zone_leak.columns)

        if missing:

            st.error(
                "Zone leakage export is missing columns: "
                + ", ".join(sorted(missing))
            )

        else:

            zone_display = zone_leak[
                [
                    "zone",
                    "resolved_leak_complaints",
                    "eligible",
                    "met_target",
                    "missed_target",
                    "miss_rate",
                    "skipped",
                    "invalid_date_order",
                ]
            ].copy()

            zone_display["miss_rate"] = (
                zone_display["miss_rate"].map(
                    lambda value: f"{value:.1f}%"
                )
            )

            zone_display = zone_display.rename(
                columns={
                    "zone": "Area / Zone",
                    "resolved_leak_complaints": "Resolved Leakage Records",
                    "eligible": "Eligible for Target Check",
                    "met_target": "Met Target",
                    "missed_target": "Missed Target",
                    "miss_rate": "Miss Rate",
                    "skipped": "Excluded Records",
                    "invalid_date_order": "Invalid Date Order",
                }
            )

            st.dataframe(
                zone_display,
                use_container_width=True,
                hide_index=True,
            )

            st.caption(
                "Miss rates are calculated using eligible complaints only. "
                "Excluded records are displayed separately and are not "
                "included in the miss-rate denominator."
            )


    # -----------------------------------------------------
    # MONTHLY LEAKAGE PERFORMANCE
    # -----------------------------------------------------

    st.subheader("Monthly Leakage Repair Performance")

    st.caption(
        "Monthly diagnostic view of leakage repair target performance. "
        "Miss rates are calculated using eligible complaints only. "
        "Results remain provisional because of source-date inconsistencies "
        "and excluded records."
    )

    if monthly_leak.empty:

        st.info(
            "Monthly leakage performance export is not available yet."
        )

    else:

        monthly_required = {
            "month",
            "resolved_leak_complaints",
            "eligible",
            "met_target",
            "missed_target",
            "skipped",
            "miss_rate",
            "invalid_date_order",
        }

        missing = monthly_required - set(monthly_leak.columns)

        if missing:

            st.error(
                "Monthly leakage export is missing columns: "
                + ", ".join(sorted(missing))
            )

        else:

            # MONTHLY MISS RATE CHART

            monthly_chart = monthly_leak[
                ["month", "miss_rate"]
            ].copy()

            monthly_chart = monthly_chart.set_index("month")

            monthly_chart = monthly_chart.rename(
                columns={
                    "miss_rate": "Miss Rate (%)"
                }
            )

            st.markdown("**Monthly Leak Repair Miss Rate**")

            st.line_chart(monthly_chart)

            # MONTHLY PERFORMANCE TABLE

            monthly_display = monthly_leak[
                [
                    "month",
                    "resolved_leak_complaints",
                    "eligible",
                    "met_target",
                    "missed_target",
                    "miss_rate",
                    "skipped",
                    "invalid_date_order",
                ]
            ].copy()

            monthly_display["month"] = (
                monthly_display["month"].dt.strftime("%B %Y")
            )

            monthly_display["miss_rate"] = (
                monthly_display["miss_rate"].map(
                    lambda value: f"{value:.1f}%"
                )
            )

            monthly_display = monthly_display.rename(
                columns={
                    "month": "Registration Month",
                    "resolved_leak_complaints": "Resolved Leakage Records",
                    "eligible": "Eligible for Target Check",
                    "met_target": "Met Target",
                    "missed_target": "Missed Target",
                    "miss_rate": "Miss Rate",
                    "skipped": "Excluded Records",
                    "invalid_date_order": "Invalid Date Order",
                }
            )

            st.dataframe(
                monthly_display,
                use_container_width=True,
                hide_index=True,
            )

            st.caption(
                "Miss rate = missed-target complaints divided by eligible "
                "complaints. Excluded records are not included in this "
                "calculation."
            )

    st.divider()

    # -----------------------------------------------------
    # DATA PRIVACY NOTE
    # -----------------------------------------------------

    st.caption(
        "Only aggregate complaint figures are displayed. "
        "Customer names, phone numbers and complaint IDs "
        "are excluded from this dashboard."
    )


except Exception as error:

    st.error(
        f"Dashboard could not load: {error}"
    )
