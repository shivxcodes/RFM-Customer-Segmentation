"""
rfm_analysis.py
===============
End-to-end Customer Segmentation using RFM Analysis.

Steps
-----
1. Load dataset into SQLite (runs the SQL queries from rfm_analysis.sql)
2. Pull RFM results back into Pandas
3. Score and segment customers (Python-side validation)
4. Generate all visualisations
5. Export final CSV

Usage
-----
    python rfm_analysis.py
"""

import os
import sqlite3
import textwrap

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")          # headless – no display needed
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
DATA_FILE    = os.path.join(BASE_DIR, "data", "transactions.csv")
SQL_FILE     = os.path.join(BASE_DIR, "sql",  "rfm_analysis.sql")
OUTPUT_DIR   = os.path.join(BASE_DIR, "outputs")
IMAGES_DIR   = os.path.join(BASE_DIR, "images")
DB_PATH      = os.path.join(BASE_DIR, "rfm_temp.db")   # temporary SQLite db

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(IMAGES_DIR, exist_ok=True)

# ── Colour palette ───────────────────────────────────────────────────────────
SEGMENT_COLORS = {
    "Champions":          "#2ecc71",
    "Loyal Customers":    "#27ae60",
    "Potential Loyalists":"#3498db",
    "Recent Customers":   "#5dade2",
    "At-Risk Customers":  "#e67e22",
    "Cannot Lose Them":   "#e74c3c",
    "Lost Customers":     "#c0392b",
    "Hibernating":        "#95a5a6",
}

# ─────────────────────────────────────────────────────────────────────────────
# 1 · Load data & run SQL
# ─────────────────────────────────────────────────────────────────────────────
def load_and_run_sql() -> pd.DataFrame:
    print("▶  Loading transactions into SQLite …")
    df_raw = pd.read_csv(DATA_FILE, parse_dates=["transaction_date"])

    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()

    # Drop any leftover views
    for obj in ["rfm_segments", "rfm_scored", "rfm_base"]:
        cur.execute(f"DROP VIEW IF EXISTS {obj}")
    cur.execute("DROP TABLE IF EXISTS transactions")
    conn.commit()

    df_raw.to_sql("transactions", conn, if_exists="replace", index=False)
    print(f"   {len(df_raw):,} rows loaded.")

    # Execute SQL file (skip CREATE TABLE – already done via pandas)
    with open(SQL_FILE) as f:
        sql = f.read()

    # Run only the VIEW creation statements
    statements = [s.strip() for s in sql.split(";") if s.strip()]
    for stmt in statements:
        upper = stmt.upper().lstrip()
        if upper.startswith("CREATE VIEW"):
            try:
                cur.execute(stmt)
            except sqlite3.OperationalError as e:
                print(f"   ⚠  Skipped: {e}")
    conn.commit()

    print("▶  Pulling RFM segments …")
    df = pd.read_sql("SELECT * FROM rfm_segments", conn)
    conn.close()
    return df


# ─────────────────────────────────────────────────────────────────────────────
# 2 · Python-side RFM scoring (standalone, no SQL dependency)
# ─────────────────────────────────────────────────────────────────────────────
def compute_rfm_python(csv_path: str = DATA_FILE) -> pd.DataFrame:
    """Alternative: compute RFM entirely in Pandas (no SQL required)."""
    df = pd.read_csv(csv_path, parse_dates=["transaction_date"])
    snapshot = df["transaction_date"].max() + pd.Timedelta(days=1)

    rfm = df.groupby("customer_id").agg(
        recency_days  = ("transaction_date", lambda x: (snapshot - x.max()).days),
        frequency     = ("transaction_id",   "count"),
        monetary_value= ("purchase_amount",  "sum"),
    ).reset_index()

    # Score 1–5
    rfm["r_score"] = pd.qcut(rfm["recency_days"], 5,
                              labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 5,
                              labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary_value"].rank(method="first"), 5,
                              labels=[1, 2, 3, 4, 5]).astype(int)

    rfm["rfm_score"] = (rfm["r_score"].astype(str) +
                        rfm["f_score"].astype(str) +
                        rfm["m_score"].astype(str))

    rfm["segment"] = rfm.apply(_label_segment, axis=1)
    rfm["monetary_value"] = rfm["monetary_value"].round(2)
    return rfm


def _label_segment(row) -> str:
    r, f, m = row["r_score"], row["f_score"], row["m_score"]
    if r >= 4 and f >= 4 and m >= 4:  return "Champions"
    if f >= 3 and m >= 3:             return "Loyal Customers"
    if r >= 3 and f <= 2:             return "Potential Loyalists"
    if r >= 3 and f >= 2 and m >= 2:  return "Recent Customers"
    if r <= 2 and f >= 3 and m >= 3:  return "At-Risk Customers"
    if r <= 2 and f >= 4 and m >= 4:  return "Cannot Lose Them"
    if r <= 2 and f <= 2 and m <= 2:  return "Lost Customers"
    return "Hibernating"


# ─────────────────────────────────────────────────────────────────────────────
# 3 · Visualisations
# ─────────────────────────────────────────────────────────────────────────────
def _save(fig, name):
    path = os.path.join(IMAGES_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    print(f"   💾 {path}")
    plt.close(fig)


def plot_segment_bar(rfm: pd.DataFrame):
    counts = (rfm["segment"].value_counts()
                .reindex(SEGMENT_COLORS.keys(), fill_value=0)
                .reset_index())
    counts.columns = ["segment", "count"]
    counts = counts[counts["count"] > 0].sort_values("count", ascending=True)

    colors = [SEGMENT_COLORS[s] for s in counts["segment"]]

    fig, ax = plt.subplots(figsize=(10, 6), facecolor="#0f1117")
    ax.set_facecolor("#0f1117")
    bars = ax.barh(counts["segment"], counts["count"], color=colors,
                   edgecolor="none", height=0.6)

    for bar, val in zip(bars, counts["count"]):
        ax.text(bar.get_width() + 5, bar.get_y() + bar.get_height() / 2,
                f"{val:,}", va="center", ha="left",
                color="white", fontsize=10, fontweight="bold")

    ax.set_xlabel("Number of Customers", color="#aaaaaa", fontsize=11)
    ax.set_title("Customer Count by RFM Segment", color="white",
                 fontsize=15, fontweight="bold", pad=15)
    ax.tick_params(colors="white")
    ax.spines[:].set_visible(False)
    ax.set_xlim(0, counts["count"].max() * 1.18)
    for side in ["top", "right", "left", "bottom"]:
        ax.spines[side].set_visible(False)
    ax.xaxis.label.set_color("#aaaaaa")
    plt.tight_layout()
    _save(fig, "01_segment_bar.png")


def plot_segment_pie(rfm: pd.DataFrame):
    counts = rfm["segment"].value_counts()
    labels = counts.index.tolist()
    sizes  = counts.values
    colors = [SEGMENT_COLORS.get(l, "#999") for l in labels]

    fig, ax = plt.subplots(figsize=(9, 9), facecolor="#0f1117")
    wedges, texts, autotexts = ax.pie(
        sizes, labels=None, colors=colors,
        autopct="%1.1f%%", startangle=140,
        pctdistance=0.82, wedgeprops=dict(linewidth=2, edgecolor="#0f1117")
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(9)

    legend_handles = [mpatches.Patch(color=SEGMENT_COLORS.get(l, "#999"), label=l)
                      for l in labels]
    ax.legend(handles=legend_handles, loc="lower center",
              bbox_to_anchor=(0.5, -0.05), ncol=2,
              frameon=False, labelcolor="white", fontsize=10)

    ax.set_title("Segment Distribution", color="white",
                 fontsize=15, fontweight="bold", pad=20)
    _save(fig, "02_segment_pie.png")


def plot_rfm_heatmap(rfm: pd.DataFrame):
    pivot = rfm.groupby(["r_score", "f_score"])["m_score"].mean().unstack(fill_value=0)

    cmap = LinearSegmentedColormap.from_list(
        "rfm", ["#1a1a2e", "#16213e", "#0f3460", "#533483", "#e94560"])

    fig, ax = plt.subplots(figsize=(8, 6), facecolor="#0f1117")
    ax.set_facecolor("#0f1117")
    sns.heatmap(pivot, ax=ax, cmap=cmap, annot=True, fmt=".1f",
                linewidths=0.5, linecolor="#0f1117",
                annot_kws={"color": "white", "fontsize": 10},
                cbar_kws={"label": "Avg Monetary Score"})

    ax.set_title("RFM Score Heatmap\n(Avg Monetary Score by R & F)", color="white",
                 fontsize=13, fontweight="bold")
    ax.set_xlabel("Frequency Score", color="#aaaaaa")
    ax.set_ylabel("Recency Score",   color="#aaaaaa")
    ax.tick_params(colors="white")
    ax.figure.axes[-1].tick_params(colors="white")
    ax.figure.axes[-1].yaxis.label.set_color("white")
    plt.tight_layout()
    _save(fig, "03_rfm_heatmap.png")


def plot_monetary_boxplot(rfm: pd.DataFrame):
    order = [s for s in SEGMENT_COLORS if s in rfm["segment"].unique()]
    palette = {s: SEGMENT_COLORS[s] for s in order}

    fig, ax = plt.subplots(figsize=(12, 6), facecolor="#0f1117")
    ax.set_facecolor("#0f1117")
    sns.boxplot(data=rfm, x="segment", y="monetary_value",
                order=order, palette=palette, ax=ax,
                flierprops=dict(marker="o", color="#ffffff44", markersize=3))

    ax.set_title("Monetary Value Distribution by Segment", color="white",
                 fontsize=14, fontweight="bold")
    ax.set_xlabel("", color="#aaaaaa")
    ax.set_ylabel("Total Spend (₹)", color="#aaaaaa")
    ax.tick_params(axis="x", colors="white", rotation=30)
    ax.tick_params(axis="y", colors="white")
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["bottom", "left"]:
        ax.spines[side].set_color("#333")
    plt.tight_layout()
    _save(fig, "04_monetary_boxplot.png")


def plot_recency_freq_scatter(rfm: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 7), facecolor="#0f1117")
    ax.set_facecolor("#0f1117")

    for seg, grp in rfm.groupby("segment"):
        ax.scatter(grp["recency_days"], grp["frequency"],
                   color=SEGMENT_COLORS.get(seg, "#999"),
                   alpha=0.6, s=40, label=seg, edgecolors="none")

    ax.set_xlabel("Recency (days since last purchase)", color="#aaaaaa", fontsize=11)
    ax.set_ylabel("Frequency (# of orders)", color="#aaaaaa", fontsize=11)
    ax.set_title("Recency vs Frequency — by Segment", color="white",
                 fontsize=14, fontweight="bold")
    ax.tick_params(colors="white")
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["bottom", "left"]:
        ax.spines[side].set_color("#333")
    ax.legend(frameon=False, labelcolor="white", fontsize=9,
               loc="upper right")
    plt.tight_layout()
    _save(fig, "05_recency_freq_scatter.png")


# ─────────────────────────────────────────────────────────────────────────────
# 4 · Summary stats
# ─────────────────────────────────────────────────────────────────────────────
def print_summary(rfm: pd.DataFrame):
    summary = (rfm.groupby("segment")
               .agg(
                   customers      = ("customer_id",    "count"),
                   avg_recency    = ("recency_days",   "mean"),
                   avg_frequency  = ("frequency",      "mean"),
                   avg_monetary   = ("monetary_value", "mean"),
                   total_revenue  = ("monetary_value", "sum"),
               )
               .round(2)
               .sort_values("total_revenue", ascending=False))

    print("\n" + "═" * 80)
    print("  RFM SEGMENT SUMMARY")
    print("═" * 80)
    print(summary.to_string())
    print("═" * 80)
    print(f"\n  Total Customers : {len(rfm):,}")
    print(f"  Total Revenue   : ₹{rfm['monetary_value'].sum():,.2f}")
    return summary


# ─────────────────────────────────────────────────────────────────────────────
# 5 · Export
# ─────────────────────────────────────────────────────────────────────────────
def export(rfm: pd.DataFrame, summary: pd.DataFrame):
    out_rfm = os.path.join(OUTPUT_DIR, "rfm_segments.csv")
    out_sum = os.path.join(OUTPUT_DIR, "segment_summary.csv")

    rfm.to_csv(out_rfm, index=False)
    summary.reset_index().to_csv(out_sum, index=False)

    print(f"\n  ✅ Exports saved:")
    print(f"     {out_rfm}")
    print(f"     {out_sum}")


# ─────────────────────────────────────────────────────────────────────────────
# 6 · Main
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n🚀  RFM Customer Segmentation Analysis")
    print("=" * 50)

    # Use Python-only pipeline (no external SQL runner needed)
    rfm = compute_rfm_python()
    print(f"   Customers processed: {len(rfm):,}")

    print("\n▶  Generating visualisations …")
    plot_segment_bar(rfm)
    plot_segment_pie(rfm)
    plot_rfm_heatmap(rfm)
    plot_monetary_boxplot(rfm)
    plot_recency_freq_scatter(rfm)

    summary = print_summary(rfm)
    export(rfm, summary)

    # Cleanup temp DB if it exists
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    print("\n✅  Analysis complete!\n")
