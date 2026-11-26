from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="Sales Performance Dashboard",
    page_icon=":material/monitoring:",
    layout="wide",
)

DATA_FILE = Path(__file__).resolve().parent / "archive" / "Sample - Superstore.csv"
REQUIRED_COLUMNS = [
    "Order ID",
    "Order Date",
    "Segment",
    "Region",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Profit",
]
METRIC_COLUMNS = ["Sales", "Profit", "Quantity", "Discount"]
CHART_COLORS = ["#2563EB", "#0F766E", "#7C3AED", "#EA580C", "#0891B2"]


@st.cache_data(show_spinner="Loading the Superstore dataset...")
def load_sales_data():
    """Load and normalize the project CSV without changing the source file."""
    data = None
    last_encoding_error = None

    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            data = pd.read_csv(
                DATA_FILE,
                encoding=encoding,
                dtype={"Postal Code": "string"},
            )
            break
        except UnicodeDecodeError as error:
            last_encoding_error = error

    if data is None:
        raise UnicodeError("The CSV could not be decoded with supported encodings.") from last_encoding_error

    data.columns = data.columns.astype(str).str.strip()
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(data.columns))
    if missing_columns:
        raise ValueError(
            "The Superstore CSV is missing required columns: "
            + ", ".join(missing_columns)
        )

    original_sales = pd.to_numeric(data["Sales"], errors="coerce").fillna(0).sum()

    for column in METRIC_COLUMNS:
        if column in data.columns:
            data[column] = pd.to_numeric(data[column], errors="coerce").fillna(0)

    for column in ("Order Date", "Ship Date"):
        if column in data.columns:
            data[column] = pd.to_datetime(data[column], format="mixed", errors="coerce")

    if "Order ID" in data.columns:
        data["Order ID"] = data["Order ID"].astype("string").str.strip()
        data["Order ID"] = data["Order ID"].replace("", pd.NA)

    text_columns = data.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        if column != "Order ID":
            data[column] = data[column].astype("string").str.strip()
            data[column] = data[column].replace("", pd.NA).fillna("Unknown")

    return data, float(original_sales)


def filter_sales_data(data, regions, categories, segments, date_range, search_term):
    """Apply the dashboard filters to a copy of the source data."""
    filtered = data

    if regions:
        filtered = filtered[filtered["Region"].isin(regions)]
    if categories:
        filtered = filtered[filtered["Category"].isin(categories)]
    if segments:
        filtered = filtered[filtered["Segment"].isin(segments)]

    if date_range and len(date_range) == 2:
        start_date, end_date = date_range
        order_dates = filtered["Order Date"].dt.date
        filtered = filtered[order_dates.between(start_date, end_date)]

    search_term = search_term.strip()
    if search_term:
        searchable_columns = [
            column
            for column in (
                "Order ID",
                "Customer Name",
                "Customer ID",
                "Product Name",
                "Product ID",
                "City",
                "State",
                "Region",
                "Category",
                "Sub-Category",
                "Segment",
            )
            if column in filtered.columns
        ]
        searchable_text = (
            filtered[searchable_columns]
            .fillna("")
            .astype("string")
            .agg(" ".join, axis=1)
        )
        matches = searchable_text.str.contains(
            search_term,
            case=False,
            regex=False,
            na=False,
        )
        filtered = filtered[matches]

    return filtered.copy()


def sales_metrics(data):
    """Calculate KPIs from the currently filtered rows."""
    total_sales = data["Sales"].sum()
    total_profit = data["Profit"].sum()
    total_orders = data["Order ID"].dropna().nunique()

    order_values = data.dropna(subset=["Order ID"]).groupby("Order ID")["Sales"].sum()
    average_order_value = order_values.mean() if not order_values.empty else 0
    profit_margin = total_profit / total_sales * 100 if total_sales else 0

    return total_sales, total_profit, total_orders, average_order_value, profit_margin


try:
    sales_data, full_dataset_sales = load_sales_data()
except FileNotFoundError:
    st.error(
        f"Could not find the Superstore CSV at `{DATA_FILE}`. "
        "Keep `Sample - Superstore.csv` in the `archive` folder beside this app."
    )
    st.stop()
except (UnicodeError, pd.errors.ParserError, ValueError) as error:
    st.error(f"Could not load the Superstore CSV: {error}")
    st.stop()


st.title("Sales Performance Dashboard")
st.caption("HCL Tech | Superstore sales, profit, and order analysis")

with st.sidebar:
    st.header("Filters")

    available_regions = sorted(sales_data["Region"].dropna().unique().tolist())
    available_categories = sorted(sales_data["Category"].dropna().unique().tolist())
    available_segments = sorted(sales_data["Segment"].dropna().unique().tolist())

    selected_regions = st.multiselect(
        "Region",
        options=available_regions,
        default=available_regions,
    )
    selected_categories = st.multiselect(
        "Category",
        options=available_categories,
        default=available_categories,
    )
    selected_segments = st.multiselect(
        "Segment",
        options=available_segments,
        default=available_segments,
    )

    valid_order_dates = sales_data["Order Date"].dropna()
    if not valid_order_dates.empty:
        minimum_date = valid_order_dates.min().date()
        maximum_date = valid_order_dates.max().date()
        selected_dates = st.date_input(
            "Order date range",
            value=(minimum_date, maximum_date),
            min_value=minimum_date,
            max_value=maximum_date,
        )
    else:
        selected_dates = None
        st.warning("No valid order dates were found; date filtering is unavailable.")

    search_term = st.text_input(
        "Search",
        placeholder="Product, customer, order ID...",
    )

filtered_data = filter_sales_data(
    sales_data,
    selected_regions,
    selected_categories,
    selected_segments,
    selected_dates,
    search_term,
)

st.caption(
    f"Source: `{DATA_FILE.name}` | {len(sales_data):,} records | "
    f"Full-dataset sales check: ${full_dataset_sales:,.2f}"
)

(
    total_sales,
    total_profit,
    total_orders,
    average_order_value,
    profit_margin,
) = sales_metrics(filtered_data)

kpi_columns = st.columns(5, gap="small")
kpi_columns[0].metric("Total Sales", f"${total_sales:,.2f}", border=True)
kpi_columns[1].metric("Total Profit", f"${total_profit:,.2f}", border=True)
kpi_columns[2].metric("Total Orders", f"{total_orders:,}", border=True)
kpi_columns[3].metric("Average Order Value", f"${average_order_value:,.2f}", border=True)
kpi_columns[4].metric("Profit Margin", f"{profit_margin:.2f}%", border=True)

if filtered_data.empty:
    st.info("No records match the selected filters. Adjust the filters or search to see results.")
else:
    monthly_sales = (
        filtered_data.dropna(subset=["Order Date"])
        .assign(Month=lambda frame: frame["Order Date"].dt.to_period("M").dt.to_timestamp())
        .groupby("Month", as_index=False)["Sales"]
        .sum()
        .sort_values("Month")
    )
    region_sales = (
        filtered_data.groupby("Region", as_index=False)["Sales"]
        .sum()
        .sort_values("Sales", ascending=False)
    )
    top_products = (
        filtered_data.groupby("Product Name", as_index=False)["Sales"]
        .sum()
        .nlargest(10, "Sales")
        .sort_values("Sales", ascending=True)
    )
    category_sales = (
        filtered_data.groupby("Category", as_index=False)["Sales"]
        .sum()
        .sort_values("Sales", ascending=False)
    )
    subcategory_profit = (
        filtered_data.groupby("Sub-Category", as_index=False)["Profit"]
        .sum()
        .sort_values("Profit", ascending=True)
    )

    first_row = st.columns(2, gap="medium")
    with first_row[0]:
        with st.container(border=True):
            st.subheader("Monthly Sales Trend")
            if monthly_sales.empty:
                st.info("No valid order dates are available for this selection.")
            else:
                figure = px.line(
                    monthly_sales,
                    x="Month",
                    y="Sales",
                    markers=True,
                    labels={"Month": "Order month", "Sales": "Sales ($)"},
                    template="plotly_white",
                )
                figure.update_traces(line_color=CHART_COLORS[0], line_width=3)
                figure.update_layout(margin=dict(l=12, r=12, t=12, b=12))
                st.plotly_chart(
                    figure,
                    width="stretch",
                    config={"displayModeBar": False},
                    alt="Monthly sales trend for the filtered orders",
                )

    with first_row[1]:
        with st.container(border=True):
            st.subheader("Region-wise Sales")
            figure = px.bar(
                region_sales,
                x="Region",
                y="Sales",
                color="Region",
                color_discrete_sequence=CHART_COLORS,
                labels={"Sales": "Sales ($)"},
                template="plotly_white",
            )
            figure.update_layout(showlegend=False, margin=dict(l=12, r=12, t=12, b=12))
            st.plotly_chart(
                figure,
                width="stretch",
                config={"displayModeBar": False},
                alt="Sales totals for each region",
            )

    second_row = st.columns(2, gap="medium")
    with second_row[0]:
        with st.container(border=True):
            st.subheader("Top 10 Products by Sales")
            figure = px.bar(
                top_products,
                x="Sales",
                y="Product Name",
                orientation="h",
                labels={"Sales": "Sales ($)", "Product Name": "Product"},
                color_discrete_sequence=[CHART_COLORS[0]],
                template="plotly_white",
            )
            figure.update_layout(margin=dict(l=12, r=12, t=12, b=12))
            st.plotly_chart(
                figure,
                width="stretch",
                config={"displayModeBar": False},
                alt="Ten products with the highest sales",
            )

    with second_row[1]:
        with st.container(border=True):
            st.subheader("Category-wise Sales")
            figure = px.pie(
                category_sales,
                names="Category",
                values="Sales",
                hole=0.58,
                color_discrete_sequence=CHART_COLORS,
                template="plotly_white",
            )
            figure.update_traces(textposition="inside", textinfo="percent+label")
            figure.update_layout(margin=dict(l=12, r=12, t=12, b=12))
            st.plotly_chart(
                figure,
                width="stretch",
                config={"displayModeBar": False},
                alt="Share of sales by product category",
            )

    with st.container(border=True):
        st.subheader("Sub-category-wise Profit")
        figure = px.bar(
            subcategory_profit,
            x="Profit",
            y="Sub-Category",
            orientation="h",
            color="Profit",
            color_continuous_scale=["#B42318", "#F8FAFC", "#15803D"],
            color_continuous_midpoint=0,
            labels={"Profit": "Profit ($)", "Sub-Category": "Sub-category"},
            template="plotly_white",
        )
        figure.add_vline(x=0, line_color="#64748B", line_width=1)
        figure.update_layout(margin=dict(l=12, r=12, t=12, b=12))
        st.plotly_chart(
            figure,
            width="stretch",
            config={"displayModeBar": False},
            alt="Profit or loss for each product sub-category",
        )

st.divider()
table_header, download_column = st.columns([3, 1], vertical_alignment="center")
with table_header:
    st.subheader("Filtered Sales Data")
    st.caption(f"Showing {len(filtered_data):,} of {len(sales_data):,} source records")
with download_column:
    st.download_button(
        "Download filtered CSV",
        data=filtered_data.to_csv(index=False).encode("utf-8-sig"),
        file_name="filtered_sales_data.csv",
        mime="text/csv",
        width="stretch",
    )

st.dataframe(
    filtered_data,
    hide_index=True,
    height=420,
    alt="Filtered Superstore order and sales records",
)

st.divider()
st.caption("Developed by Prachi Choudhary | HCL Tech Data Analyst Project")
