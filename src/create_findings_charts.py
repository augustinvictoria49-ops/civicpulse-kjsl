
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# -----------------------------------------------------
# PROJECT FOLDERS
# -----------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

CHART_DIR = ROOT / "report" / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)


# -----------------------------------------------------
# LOAD DASHBOARD EXPORTS
# -----------------------------------------------------

metrics = pd.read_csv(
    ROOT / "dashboard" / "submission_exports" / "dashboard_metrics.csv"
)

zones = pd.read_csv(
    ROOT / "dashboard" / "submission_exports" / "dashboard_zone_leak_performance.csv"
)

monthly = pd.read_csv(
    ROOT / "dashboard" / "submission_exports" / "dashboard_monthly_leak_performance.csv"
)

# -----------------------------------------------------
# CHART 1: LEAK REPAIR MISS RATE BY ZONE
# -----------------------------------------------------

zones = zones.sort_values("miss_rate", ascending=True)

plt.figure(figsize=(11, 9))

bars = plt.barh(
    zones["zone"].astype(str),
    zones["miss_rate"]
)

plt.xlabel("Miss rate (%)")
plt.ylabel("Zone label in source data")
plt.title("Observed Leak Repair Miss Rate by Source Zone Label")

# Show eligible complaint counts beside each bar
for bar, eligible in zip(bars, zones["eligible"]):

    plt.text(
        bar.get_width() + 0.5,
        bar.get_y() + bar.get_height() / 2,
        f"{bar.get_width():.1f}% (n={int(eligible)})",
        va="center"
    )

plt.tight_layout()

plt.savefig(
    CHART_DIR / "chart1_zone_miss_rate.png",
    dpi=200
)

plt.close()


# -----------------------------------------------------
# CHART 2: MONTHLY LEAK REPAIR MISS RATE
# -----------------------------------------------------

monthly["month"] = pd.to_datetime(monthly["month"])

monthly = monthly.sort_values("month")

month_labels = monthly["month"].dt.strftime("%b %Y")

plt.figure(figsize=(11, 5))

plt.plot(
    month_labels,
    monthly["miss_rate"],
    marker="o"
)

# Display the miss rate above each monthly point
for month, rate in zip(month_labels, monthly["miss_rate"]):

    plt.annotate(
        f"{rate:.1f}%",
        (month, rate),
        textcoords="offset points",
        xytext=(0, 8),
        ha="center",
        fontsize=8
    )

plt.xlabel("Registration month")
plt.ylabel("Miss rate (%)")
plt.title("Monthly Leak Repair Miss Rate")

plt.xticks(rotation=45, ha="right")

plt.tight_layout()

plt.savefig(
    CHART_DIR / "chart2_monthly_miss_rate.png",
    dpi=200
)

plt.close()

# CHART 3: OVERALL COMPLAINT PERFORMANCE INDICATORS

fig, axes = plt.subplots(2, 3, figsize=(13, 7))
fig.suptitle(
    "Overall Complaint Performance Indicators",
    fontsize=16,
    fontweight="bold"
)

m = metrics.iloc[0]

kpis = [
    ("Total Complaints", f"{int(m['total_complaints']):,}", ""),
    ("Open Backlog", f"{int(m['open_backlog']):,}", ""),
    ("Median Resolution Time", f"{float(m['median_time_to_resolve']):.2f}", "hours"),
    ("90th-Percentile Resolution Time", f"{float(m['p90_time_to_resolve']):.2f}", "hours"),
    (
        "Resolved Within Target",
        f"{float(m['resolved_within_target']):.1f}%",
        f"of {int(m['eligible_resolved_complaints']):,} eligible resolved complaints"
    ),
]

for ax, (label, value, note) in zip(axes.flat, kpis):
    ax.set_axis_off()
    ax.text(
        0.5, 0.62, value,
        ha="center",
        va="center",
        fontsize=23,
        fontweight="bold"
    )
    ax.text(
        0.5, 0.34, label,
        ha="center",
        va="center",
        fontsize=11,
        wrap=True
    )
    if note:
        ax.text(
            0.5, 0.16, note,
            ha="center",
            va="center",
            fontsize=9,
            wrap=True
        )

# Hide the unused sixth panel
axes.flat[5].set_axis_off()

fig.tight_layout(rect=[0, 0, 1, 0.92])
fig.savefig(
    CHART_DIR / "chart3_overall_complaint_performance.png",
    dpi=200,
    bbox_inches="tight"
)
plt.close(fig)

print("Chart 3 saved: Overall Complaint Performance Indicators")

# -----------------------------------------------------
# CHART 4: RESOLUTION DATE COMPLETENESS
# -----------------------------------------------------

labels = [
    "Actual",
    "Estimated",
    "Missing"
]

values = [
    int(m["actual_resolution_dates"]),
    int(m["estimated_resolution_dates"]),
    int(m["missing_resolution_dates"])
]

plt.figure(figsize=(8, 5))

bars = plt.bar(labels, values)

plt.ylabel("Number of complaints")
plt.title("Resolution Date Completeness")

for bar, value in zip(bars, values):

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        f"{value:,}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()

plt.savefig(
    CHART_DIR / "chart4_resolution_dates.png",
    dpi=200
)

plt.close()


# -----------------------------------------------------
# COMPLETION MESSAGE
# -----------------------------------------------------

print("Four charts saved successfully.")

print("Chart folder:", CHART_DIR)
