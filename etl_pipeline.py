"""
ETL Pipeline — E-commerce Sales Analytics
==========================================
Extracts raw sales data, applies business transformations,
and loads a clean analytical model into SQLite for BI consumption.

Author: Emanuelle Cardoso
"""

import pandas as pd
import sqlite3
import os
import logging
from datetime import datetime

# ── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
log = logging.getLogger(__name__)

# ── Config ─────────────────────────────────────────────────────────────────
RAW_DIR       = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
DB_PATH       = os.path.join(PROCESSED_DIR, "sales_analytics.db")

DATA_URL = (
    "https://raw.githubusercontent.com/datasciencedojo/datasets/master/"
    "titanic.csv"  # placeholder — replaced by generate_sample_data()
)


# ══════════════════════════════════════════════════════════════════════════════
# EXTRACT
# ══════════════════════════════════════════════════════════════════════════════

def generate_sample_data() -> pd.DataFrame:
    """
    Generates a realistic e-commerce sales dataset.
    In production, this layer would read from an API, S3 bucket, or ERP export.
    """
    import numpy as np

    log.info("Generating raw sales dataset...")

    np.random.seed(42)
    n = 5_000

    categories   = ["Electronics", "Apparel", "Home & Kitchen", "Books", "Sports"]
    channels     = ["Marketplace", "Direct", "Wholesale", "Retail"]
    regions      = ["Southeast", "South", "Northeast", "North", "Midwest"]
    statuses     = ["Delivered", "Returned", "Cancelled", "Pending"]
    status_probs = [0.78, 0.10, 0.07, 0.05]

    dates = pd.date_range("2023-01-01", "2024-12-31", periods=n)

    df = pd.DataFrame({
        "order_id":       [f"ORD-{100000 + i}" for i in range(n)],
        "order_date":     dates,
        "category":       np.random.choice(categories, n),
        "channel":        np.random.choice(channels, n),
        "region":         np.random.choice(regions, n),
        "units_sold":     np.random.randint(1, 20, n),
        "unit_price":     np.round(np.random.uniform(15, 800, n), 2),
        "discount_pct":   np.round(np.random.uniform(0, 0.35, n), 2),
        "cost_per_unit":  np.round(np.random.uniform(8, 500, n), 2),
        "status":         np.random.choice(statuses, n, p=status_probs),
        "customer_id":    np.random.randint(1000, 4000, n),
    })

    raw_path = os.path.join(RAW_DIR, "sales_raw.csv")
    os.makedirs(RAW_DIR, exist_ok=True)
    df.to_csv(raw_path, index=False)
    log.info(f"Raw data saved → {raw_path}  ({len(df):,} rows)")
    return df


def extract() -> pd.DataFrame:
    raw_path = os.path.join(RAW_DIR, "sales_raw.csv")
    if os.path.exists(raw_path):
        log.info("Raw file found — reading from disk.")
        return pd.read_csv(raw_path, parse_dates=["order_date"])
    return generate_sample_data()


# ══════════════════════════════════════════════════════════════════════════════
# TRANSFORM
# ══════════════════════════════════════════════════════════════════════════════

def transform(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """
    Applies business rules and returns a dict of analytical tables.
    Follows a star-schema-inspired model: one fact table + dimension tables.
    """
    log.info("Starting transformation layer...")

    # ── Data quality ────────────────────────────────────────────────────────
    initial_rows = len(df)
    df = df.dropna(subset=["order_id", "order_date", "unit_price"])
    df = df[df["unit_price"] > 0]
    df = df[df["units_sold"] > 0]
    log.info(f"Data quality: {initial_rows - len(df)} rows removed, {len(df):,} kept.")

    # ── Business metrics ────────────────────────────────────────────────────
    df["gross_revenue"]  = df["units_sold"] * df["unit_price"]
    df["discount_amt"]   = df["gross_revenue"] * df["discount_pct"]
    df["net_revenue"]    = df["gross_revenue"] - df["discount_amt"]
    df["total_cost"]     = df["units_sold"] * df["cost_per_unit"]
    df["gross_margin"]   = df["net_revenue"] - df["total_cost"]
    df["margin_pct"]     = (df["gross_margin"] / df["net_revenue"]).round(4)

    # ── Date dimension ──────────────────────────────────────────────────────
    df["year"]      = df["order_date"].dt.year
    df["month"]     = df["order_date"].dt.month
    df["month_name"]= df["order_date"].dt.strftime("%b")
    df["quarter"]   = df["order_date"].dt.quarter
    df["week"]      = df["order_date"].dt.isocalendar().week.astype(int)
    df["weekday"]   = df["order_date"].dt.day_name()

    # ── Segment flag ────────────────────────────────────────────────────────
    df["revenue_segment"] = pd.cut(
        df["net_revenue"],
        bins=[0, 100, 500, 2000, float("inf")],
        labels=["Low", "Mid", "High", "Premium"]
    )

    # ── Fact table ──────────────────────────────────────────────────────────
    fact_sales = df[[
        "order_id", "order_date", "year", "month", "month_name",
        "quarter", "week", "weekday", "customer_id",
        "category", "channel", "region", "status",
        "units_sold", "unit_price", "discount_pct", "discount_amt",
        "gross_revenue", "net_revenue", "total_cost",
        "gross_margin", "margin_pct", "revenue_segment"
    ]].copy()

    # ── Aggregated views (ready for BI) ─────────────────────────────────────
    monthly_kpis = (
        df[df["status"] == "Delivered"]
        .groupby(["year", "month", "month_name", "quarter"])
        .agg(
            orders        = ("order_id", "count"),
            units_sold    = ("units_sold", "sum"),
            gross_revenue = ("gross_revenue", "sum"),
            net_revenue   = ("net_revenue", "sum"),
            gross_margin  = ("gross_margin", "sum"),
            avg_ticket    = ("net_revenue", "mean"),
            unique_customers = ("customer_id", "nunique"),
        )
        .round(2)
        .reset_index()
    )
    monthly_kpis["margin_pct"] = (
        monthly_kpis["gross_margin"] / monthly_kpis["net_revenue"]
    ).round(4)

    category_perf = (
        df[df["status"] == "Delivered"]
        .groupby(["category", "channel"])
        .agg(
            orders        = ("order_id", "count"),
            net_revenue   = ("net_revenue", "sum"),
            gross_margin  = ("gross_margin", "sum"),
            avg_discount  = ("discount_pct", "mean"),
            units_sold    = ("units_sold", "sum"),
        )
        .round(2)
        .reset_index()
    )

    regional_summary = (
        df[df["status"] == "Delivered"]
        .groupby(["region", "year", "quarter"])
        .agg(
            net_revenue  = ("net_revenue", "sum"),
            gross_margin = ("gross_margin", "sum"),
            orders       = ("order_id", "count"),
        )
        .round(2)
        .reset_index()
    )

    return {
        "fact_sales":        fact_sales,
        "monthly_kpis":      monthly_kpis,
        "category_perf":     category_perf,
        "regional_summary":  regional_summary,
    }


# ══════════════════════════════════════════════════════════════════════════════
# LOAD
# ══════════════════════════════════════════════════════════════════════════════

def load(tables: dict[str, pd.DataFrame]) -> None:
    """
    Loads all analytical tables into SQLite.
    The database is ready to be connected directly in Apache Superset or Power BI.
    """
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    log.info(f"Loading {len(tables)} tables into SQLite → {DB_PATH}")

    with sqlite3.connect(DB_PATH) as conn:
        for table_name, df in tables.items():
            df.to_sql(table_name, conn, if_exists="replace", index=False)
            log.info(f"  ✓ {table_name:<25} {len(df):>6,} rows")

    log.info("Load complete.")


# ══════════════════════════════════════════════════════════════════════════════
# ORCHESTRATOR
# ══════════════════════════════════════════════════════════════════════════════

def run_pipeline():
    start = datetime.now()
    log.info("=" * 60)
    log.info("ETL PIPELINE STARTED")
    log.info("=" * 60)

    raw_df   = extract()
    tables   = transform(raw_df)
    load(tables)

    elapsed = (datetime.now() - start).seconds
    log.info(f"Pipeline finished in {elapsed}s")
    log.info("=" * 60)


if __name__ == "__main__":
    run_pipeline()
