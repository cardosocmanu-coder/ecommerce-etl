"""
Analysis & Visualization
========================
Reads the processed SQLite database and generates analytical charts
ready to be replicated in Apache Superset or Power BI.

Author: Emanuelle Cardoso
"""

import sqlite3
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

DB_PATH  = os.path.join(os.path.dirname(__file__), "..", "data", "processed", "sales_analytics.db")
OUT_DIR  = os.path.join(os.path.dirname(__file__), "..", "docs", "charts")
os.makedirs(OUT_DIR, exist_ok=True)

PALETTE  = ["#2563EB", "#16A34A", "#DC2626", "#D97706", "#7C3AED"]
BG_COLOR = "#F8FAFC"

def load(query: str) -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(query, conn)

plt.rcParams.update({
    "figure.facecolor": BG_COLOR,
    "axes.facecolor":   BG_COLOR,
    "axes.spines.top":   False,
    "axes.spines.right": False,
    "font.family":       "sans-serif",
    "axes.titleweight":  "bold",
    "axes.titlesize":    13,
})


# ── 1. Monthly Revenue Trend ─────────────────────────────────
def chart_monthly_trend():
    df = load("""
        SELECT year || '-' || printf('%02d', month) AS period,
               net_revenue
        FROM   monthly_kpis
        ORDER  BY year, month
    """)
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(df["period"], df["net_revenue"] / 1e6, color=PALETTE[0], linewidth=2.5, marker="o", markersize=4)
    ax.fill_between(df["period"], df["net_revenue"] / 1e6, alpha=0.1, color=PALETTE[0])
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"R$ {x:.1f}M"))
    ax.set_title("Monthly Net Revenue")
    ax.set_xlabel("")
    plt.xticks(rotation=45, ha="right", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "01_monthly_revenue.png"), dpi=150)
    plt.close()
    print("✓ 01_monthly_revenue.png")


# ── 2. Revenue by Category ───────────────────────────────────
def chart_category():
    df = load("""
        SELECT category,
               ROUND(SUM(net_revenue) / 1e6, 2) AS revenue_m,
               ROUND(SUM(gross_margin) / SUM(net_revenue) * 100, 1) AS margin_pct
        FROM   fact_sales
        WHERE  status = 'Delivered'
        GROUP  BY category
        ORDER  BY revenue_m DESC
    """)
    fig, ax1 = plt.subplots(figsize=(9, 5))
    bars = ax1.barh(df["category"], df["revenue_m"], color=PALETTE[0], alpha=0.85)
    ax1.set_xlabel("Net Revenue (R$ M)")
    ax1.set_title("Revenue & Margin by Category")

    ax2 = ax1.twiny()
    ax2.plot(df["margin_pct"], df["category"], "o--", color=PALETTE[1], linewidth=1.5)
    ax2.set_xlabel("Margin %", color=PALETTE[1])
    ax2.tick_params(axis="x", colors=PALETTE[1])

    for bar, val in zip(bars, df["revenue_m"]):
        ax1.text(val + 0.02, bar.get_y() + bar.get_height() / 2,
                 f"{val:.1f}M", va="center", fontsize=9)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "02_category_revenue.png"), dpi=150)
    plt.close()
    print("✓ 02_category_revenue.png")


# ── 3. Order Status Funnel ───────────────────────────────────
def chart_status_funnel():
    df = load("""
        SELECT status,
               COUNT(*) AS orders,
               ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS share_pct
        FROM   fact_sales
        GROUP  BY status
        ORDER  BY orders DESC
    """)
    colors = [PALETTE[1], PALETTE[2], PALETTE[3], PALETTE[4]]
    fig, ax = plt.subplots(figsize=(7, 5))
    wedges, texts, autotexts = ax.pie(
        df["orders"], labels=df["status"], autopct="%1.1f%%",
        colors=colors, startangle=140, pctdistance=0.75
    )
    for t in autotexts:
        t.set_fontsize(9)
    ax.set_title("Order Status Distribution")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "03_order_status.png"), dpi=150)
    plt.close()
    print("✓ 03_order_status.png")


# ── 4. Channel Share by Quarter ──────────────────────────────
def chart_channel_quarter():
    df = load("""
        SELECT quarter,
               channel,
               ROUND(SUM(net_revenue) / 1e6, 2) AS revenue_m
        FROM   fact_sales
        WHERE  status = 'Delivered' AND year = 2024
        GROUP  BY quarter, channel
        ORDER  BY quarter
    """)
    pivot = df.pivot(index="quarter", columns="channel", values="revenue_m").fillna(0)
    pivot.index = [f"Q{q}" for q in pivot.index]

    fig, ax = plt.subplots(figsize=(9, 5))
    pivot.plot(kind="bar", ax=ax, color=PALETTE[:len(pivot.columns)], width=0.65, edgecolor="white")
    ax.set_title("Revenue by Channel — 2024 Quarterly")
    ax.set_xlabel("")
    ax.set_ylabel("Net Revenue (R$ M)")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{x:.1f}M"))
    ax.legend(title="Channel", bbox_to_anchor=(1, 1))
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "04_channel_quarter.png"), dpi=150)
    plt.close()
    print("✓ 04_channel_quarter.png")


if __name__ == "__main__":
    print("Generating charts...\n")
    chart_monthly_trend()
    chart_category()
    chart_status_funnel()
    chart_channel_quarter()
    print("\nAll charts saved to docs/charts/")
