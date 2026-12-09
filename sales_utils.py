"""Reusable data preparation and analysis helpers for SalesLens."""
from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ["order_id", "order_date", "product", "quantity", "unit_price"]
ALIASES = {
    "orderid": "order_id", "date": "order_date", "purchase_date": "order_date",
    "product_name": "product", "item": "product", "qty": "quantity",
    "units": "quantity", "price": "unit_price", "selling_price": "unit_price",
    "discount_rate": "discount", "location": "city", "region": "city",
    "product_category": "category",
}


def clean_sales_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Normalize, validate and enrich a raw sales dataframe."""
    if raw is None or raw.empty:
        raise ValueError("The uploaded CSV has no rows.")

    data = raw.copy()
    data.columns = [
        str(column).strip().lower().replace(" ", "_").replace("-", "_")
        for column in data.columns
    ]
    data = data.rename(columns={column: ALIASES.get(column, column) for column in data.columns})

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing_columns:
        raise ValueError("Missing required columns: " + ", ".join(missing_columns))

    for column in ("quantity", "unit_price"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    if "discount" not in data.columns:
        data["discount"] = 0.0
    data["discount"] = pd.to_numeric(data["discount"], errors="coerce")
    data["order_date"] = pd.to_datetime(data["order_date"], errors="coerce")

    if "category" not in data.columns:
        data["category"] = "Uncategorized"
    if "city" not in data.columns:
        data["city"] = "Unknown"

    uploaded_rows = len(data)
    duplicates_removed = int(data.duplicated().sum())
    data = data.drop_duplicates().copy()

    missing_required_rows = int(data[REQUIRED_COLUMNS].isna().any(axis=1).sum())
    data = data.dropna(subset=REQUIRED_COLUMNS).copy()

    invalid_rows = int(((data["quantity"] <= 0) | (data["unit_price"] < 0)).sum())
    data = data[(data["quantity"] > 0) & (data["unit_price"] >= 0)].copy()

    data["product"] = data["product"].astype(str).str.strip()
    data = data[data["product"].ne("")].copy()
    data["city"] = data["city"].fillna("Unknown").astype(str).str.strip()
    data["category"] = data["category"].fillna("Uncategorized").astype(str).str.strip()
    data["discount"] = data["discount"].fillna(0.0)
    data.loc[data["discount"] > 1, "discount"] /= 100.0
    data["discount"] = data["discount"].clip(0.0, 1.0)

    data["gross_sales"] = data["quantity"] * data["unit_price"]
    data["sales"] = data["gross_sales"] * (1.0 - data["discount"])
    data["month"] = data["order_date"].dt.to_period("M").astype(str)

    quality = {
        "Rows uploaded": int(uploaded_rows),
        "Duplicates removed": int(duplicates_removed),
        "Missing required rows removed": int(missing_required_rows),
        "Invalid quantity/price rows removed": int(invalid_rows),
        "Clean rows": int(len(data)),
    }
    return data.reset_index(drop=True), quality


def build_summary(data: pd.DataFrame) -> dict[str, Any]:
    """Return headline KPIs and ranked breakdowns for cleaned sales data."""
    revenue = float(data["sales"].sum())
    orders = int(data["order_id"].nunique())
    units = float(data["quantity"].sum())
    return {
        "revenue": revenue,
        "orders": orders,
        "units": units,
        "average_order_value": revenue / orders if orders else 0.0,
        "monthly": data.groupby("month", as_index=False)["sales"].sum().sort_values("month"),
        "products": data.groupby("product", as_index=False).agg(
            units_sold=("quantity", "sum"), revenue=("sales", "sum"),
            orders=("order_id", "nunique"),
        ).sort_values("revenue", ascending=False),
        "cities": data.groupby("city", as_index=False)["sales"].sum().sort_values("sales", ascending=False),
        "categories": data.groupby("category", as_index=False).agg(
            revenue=("sales", "sum"), units_sold=("quantity", "sum"),
            orders=("order_id", "nunique"),
        ).sort_values("revenue", ascending=False),
    }
