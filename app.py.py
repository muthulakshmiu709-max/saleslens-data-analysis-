from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from sales_utils import build_summary, clean_sales_data

st.set_page_config(page_title="SalesLens | Sales Analytics", page_icon="📊", layout="wide")

st.title("📊 SalesLens")
st.caption("Sales Data Analysis Using Python · Interactive analytics dashboard")
st.write("Turn raw sales records into clear performance metrics, trends and business insights.")

DATA_PATH = Path(__file__).parent / "data" / "sales_data.csv"

@st.cache_data
def load_demo_data():
    return pd.read_csv(DATA_PATH)

with st.sidebar:
    st.header("Data & filters")
    uploaded_files = st.file_uploader(
        "Upload sales CSV file(s)", type=["csv"], accept_multiple_files=True,
        help="Upload one or more CSV files. They will be combined before analysis.",
    )
    st.caption("Required columns: order_id, order_date, product, quantity, unit_price")
    st.caption("Optional columns: category, city, discount")

try:
    if uploaded_files:
        raw_data = pd.concat([pd.read_csv(file) for file in uploaded_files], ignore_index=True)
        source_label = f"{len(uploaded_files)} uploaded CSV file(s)"
    else:
        raw_data = load_demo_data()
        source_label = "included sample dataset"
    cleaned_data, quality_report = clean_sales_data(raw_data)
except Exception as error:
    st.error(f"Could not process the data: {error}")
    st.stop()

if cleaned_data.empty:
    st.warning("No valid sales records remain after cleaning. Check the required columns and values.")
    st.stop()

st.success(f"Loaded {len(cleaned_data):,} valid records from the {source_label}.")

with st.sidebar:
    years = sorted(cleaned_data["order_date"].dt.year.unique().tolist())
    cities = sorted(cleaned_data["city"].dropna().unique().tolist())
    selected_years = st.multiselect("Filter by year", years, default=years)
    selected_cities = st.multiselect("Filter by city", cities, default=cities)

filtered = cleaned_data[
    cleaned_data["order_date"].dt.year.isin(selected_years)
    & cleaned_data["city"].isin(selected_cities)
].copy()

if filtered.empty:
    st.warning("No records match the selected filters. Select another year or city.")
    st.stop()

summary = build_summary(filtered)

st.subheader("Business overview")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total revenue", f"₹{summary['revenue']:,.2f}")
k2.metric("Unique orders", f"{summary['orders']:,}")
k3.metric("Units sold", f"{summary['units']:,.0f}")
k4.metric("Average order value", f"₹{summary['average_order_value']:,.2f}")

st.subheader("Sales analysis")
chart1, chart2 = st.columns(2)
with chart1:
    st.markdown("**Monthly revenue trend**")
    monthly = summary["monthly"]
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.plot(monthly["month"], monthly["sales"], marker="o", linewidth=2)
    ax.set_ylabel("Revenue (₹)")
    ax.set_xlabel("Month")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)
with chart2:
    st.markdown("**Top products by revenue**")
    top_products = summary["products"].head(8).sort_values("revenue")
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.barh(top_products["product"], top_products["revenue"])
    ax.set_xlabel("Revenue (₹)")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

chart3, chart4 = st.columns(2)
with chart3:
    st.markdown("**Revenue by city**")
    city_data = summary["cities"]
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.bar(city_data["city"], city_data["sales"])
    ax.set_ylabel("Revenue (₹)")
    ax.tick_params(axis="x", rotation=35)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)
with chart4:
    st.markdown("**Revenue by category**")
    category_data = summary["categories"]
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.bar(category_data["category"], category_data["revenue"])
    ax.set_ylabel("Revenue (₹)")
    ax.tick_params(axis="x", rotation=35)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

st.subheader("Performance details")
tab1, tab2, tab3 = st.tabs(["Products", "Categories", "Cities"])
with tab1:
    st.dataframe(summary["products"], use_container_width=True, hide_index=True)
with tab2:
    st.dataframe(summary["categories"], use_container_width=True, hide_index=True)
with tab3:
    st.dataframe(summary["cities"], use_container_width=True, hide_index=True)

st.subheader("Business insights")
monthly = summary["monthly"]
products = summary["products"]
cities = summary["cities"]
categories = summary["categories"]
if not monthly.empty:
    best_month = monthly.loc[monthly["sales"].idxmax()]
    st.markdown(f"- Highest-revenue month: **{best_month['month']}** (₹{best_month['sales']:,.2f}).")
if not products.empty:
    best_product = products.iloc[0]
    st.markdown(f"- Highest-revenue product: **{best_product['product']}** (₹{best_product['revenue']:,.2f}).")
if not cities.empty:
    best_city = cities.iloc[0]
    st.markdown(f"- Highest-revenue city: **{best_city['city']}** (₹{best_city['sales']:,.2f}).")
if not categories.empty:
    best_category = categories.iloc[0]
    st.markdown(f"- Leading category by revenue: **{best_category['category']}** (₹{best_category['revenue']:,.2f}).")
st.markdown(
    "- Suggested action: compare lower-performing months and locations, then test focused promotions "
    "and review the results before making inventory decisions."
)

with st.expander("Data quality report", expanded=False):
    st.dataframe(pd.DataFrame([quality_report]), use_container_width=True, hide_index=True)
    st.caption("Cleaning is applied before the dashboard metrics and charts are calculated.")

with st.expander("Preview cleaned records", expanded=False):
    st.dataframe(filtered.head(50), use_container_width=True, hide_index=True)

st.subheader("Download results")
download1, download2 = st.columns(2)
with download1:
    st.download_button(
        "⬇️ Download cleaned sales CSV",
        filtered.to_csv(index=False).encode("utf-8-sig"),
        file_name="saleslens_cleaned_data.csv", mime="text/csv", use_container_width=True,
    )
with download2:
    summary_text = (
        "SalesLens — Sales Analysis Summary\n"
        f"Records analysed: {len(filtered)}\n"
        f"Total revenue: ₹{summary['revenue']:,.2f}\n"
        f"Unique orders: {summary['orders']}\n"
        f"Units sold: {summary['units']:,.0f}\n"
        f"Average order value: ₹{summary['average_order_value']:,.2f}\n"
    )
    st.download_button(
        "⬇️ Download analysis summary", summary_text,
        file_name="saleslens_analysis_summary.txt", mime="text/plain", use_container_width=True,
    )

st.divider()
st.caption("Built with Python · Streamlit · Pandas · NumPy · Matplotlib | Demo data is synthetic.")
