# E-commerce Sales — ETL & Analytics Pipeline

End-to-end ETL pipeline that extracts, transforms, and loads e-commerce sales data into a structured analytical model — ready for Apache Superset, Power BI, or any SQL-based BI tool.

---

## Overview

This project simulates a real-world BI engineering workflow:

```
Raw Data (CSV)  →  ETL Pipeline (Python)  →  Analytical DB (SQLite)  →  BI Dashboard (Superset / Power BI)
```

Built as a portfolio project demonstrating skills in data engineering, SQL analytics, and BI-ready data modeling.

---

## Project Structure

```
ecommerce-etl/
│
├── data/
│   ├── raw/                  # Source data (CSV)
│   └── processed/            # Output database (SQLite)
│
├── src/
│   ├── etl_pipeline.py       # Main ETL orchestrator (Extract → Transform → Load)
│   ├── analysis.py           # Analytical charts from the processed DB
│   └── queries.sql           # Business queries ready for Superset
│
├── docs/
│   └── charts/               # Auto-generated charts (PNG)
│
├── requirements.txt
└── README.md
```

---

## Tech Stack

| Layer | Tools |
|---|---|
| Language | Python 3.10+ |
| ETL | pandas, SQLite3 |
| Analytics | SQL (window functions, CTEs, aggregations) |
| Visualization | matplotlib |
| BI-ready output | SQLite → Apache Superset / Power BI |

---

## How to Run

```bash
# 1. Clone the repository
git clone https://github.com/cardosocmanu-coder/ecommerce-etl.git
cd ecommerce-etl

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the ETL pipeline
python src/etl_pipeline.py

# 4. Generate analytical charts
python src/analysis.py
```

The pipeline will:
- Generate a realistic 5,000-row sales dataset
- Apply business transformations (revenue, margin, segments)
- Load 4 analytical tables into `data/processed/sales_analytics.db`
- Export charts to `docs/charts/`

---

## Data Model

### Fact Table: `fact_sales`
| Column | Description |
|---|---|
| `order_id` | Unique order identifier |
| `order_date` | Transaction date |
| `category` | Product category |
| `channel` | Sales channel (Marketplace, Direct, Wholesale, Retail) |
| `region` | Geographic region |
| `status` | Order status (Delivered, Returned, Cancelled, Pending) |
| `net_revenue` | Revenue after discount |
| `gross_margin` | Net revenue minus cost |
| `margin_pct` | Gross margin percentage |
| `revenue_segment` | Low / Mid / High / Premium |

### Aggregated Views
| Table | Description |
|---|---|
| `monthly_kpis` | Monthly revenue, margin, avg ticket, unique customers |
| `category_perf` | Performance by category and channel |
| `regional_summary` | Revenue and margin by region and quarter |

---

## SQL Highlights

The `queries.sql` file contains 8 production-ready analytical queries:

- Revenue & Margin KPIs (YoY comparison)
- Monthly trend with MoM growth (window functions)
- Category performance ranking
- Channel mix by quarter (% share with window functions)
- Regional heatmap (margin by region x category)
- Order status funnel
- Customer retention proxy (repeat purchase rate)
- Top 10 high-margin days

---

## Charts Generated

| # | Chart |
|---|---|
| 1 | Monthly Net Revenue Trend |
| 2 | Revenue & Margin by Category |
| 3 | Order Status Distribution |
| 4 | Revenue by Channel — Quarterly |

---

## Connecting to Apache Superset

1. Run the ETL pipeline to generate `sales_analytics.db`
2. In Superset: Settings → Database Connections → + Database
3. Select SQLite and point to the `.db` file path
4. Import the queries from `src/queries.sql` as SQL Lab queries
5. Build charts directly from the analytical tables

---

## Author

Emanuelle Cardoso
Economics Student @ UERJ | S&OP Intern @ Moove/Cosan
LinkedIn: https://www.linkedin.com/in/cardosocmanu
GitHub: https://github.com/cardosocmanu-coder
