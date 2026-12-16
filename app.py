import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Retail Sales Intelligence", page_icon="📈", layout="wide")

# ---------- Theme ----------
st.markdown("""
<style>
    .main {background-color: #f7f9fc;}
    [data-testid="stMetric"] {
        background: white; padding: 16px 18px; border-radius: 13px;
        border: 1px solid #e7ebf2; box-shadow: 0 2px 8px rgba(20,40,80,.04);
    }
    .block-container {padding-top: 1.6rem; padding-bottom: 2rem;}
    h1, h2, h3 {color: #172554;}
</style>
""", unsafe_allow_html=True)

st.title("📈 Retail Sales Intelligence")
st.caption("Interactive data visualization & business storytelling dashboard")

# ---------- Load data ----------
@st.cache_data
def load_csv(file):
    return pd.read_csv(file)

uploaded = st.sidebar.file_uploader("Upload your sales CSV", type=["csv"])
default_path = "Dataset/Retail_Store_Daily_Sales.csv"

if uploaded is not None:
    df = load_csv(uploaded)
else:
    try:
        df = pd.read_csv(default_path)
        st.sidebar.success("Loaded CSV from Dataset folder.")
    except Exception:
        st.info("👈 Upload your retail sales CSV in the sidebar to launch the dashboard.")
        st.markdown("""
        ### What this dashboard includes
        - KPI summary cards
        - Date trend and category/region comparisons
        - Interactive filters
        - Product/customer relationship exploration
        - Distribution and correlation analysis
        - Downloadable filtered data
        """)
        st.stop()

df.columns = [str(c).strip() for c in df.columns]
if df.empty:
    st.error("The uploaded CSV has no rows.")
    st.stop()

# Parse likely date columns without forcing non-date fields
for col in df.columns:
    if df[col].dtype == "object" and any(k in col.lower() for k in ["date", "time", "day"]):
        parsed = pd.to_datetime(df[col], errors="coerce")
        if parsed.notna().mean() >= 0.5:
            df[col] = parsed

numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
date_cols = df.select_dtypes(include=["datetime64[ns]", "datetimetz"]).columns.tolist()
cat_cols = [c for c in df.columns if c not in numeric_cols + date_cols and df[c].nunique(dropna=True) <= 100]

def choose(options, preferred=None):
    if not options:
        return None
    if preferred:
        for p in preferred:
            for c in options:
                if p in c.lower():
                    return c
    return options[0]

# ---------- Sidebar filters ----------
st.sidebar.header("🔎 Dashboard Filters")
filtered = df.copy()

if date_cols:
    date_col_filter = st.sidebar.selectbox("Date field", date_cols)
    valid_dates = filtered[date_col_filter].dropna()
    if not valid_dates.empty:
        start, end = valid_dates.min().date(), valid_dates.max().date()
        date_range = st.sidebar.date_input("Date range", (start, end))
        if isinstance(date_range, tuple) and len(date_range) == 2:
            filtered = filtered[
                filtered[date_col_filter].isna() |
                ((filtered[date_col_filter].dt.date >= date_range[0]) &
                 (filtered[date_col_filter].dt.date <= date_range[1]))
            ]

filterable = [c for c in cat_cols if 1 < df[c].nunique(dropna=True) <= 40]
for col in filterable[:5]:
    vals = sorted(df[col].dropna().astype(str).unique().tolist())
    selected = st.sidebar.multiselect(col, vals, default=vals)
    if selected:
        filtered = filtered[filtered[col].astype(str).isin(selected)]

if filtered.empty:
    st.warning("No records match the selected filters. Adjust the filters in the sidebar.")
    st.stop()

# ---------- Field selection ----------
st.sidebar.divider()
st.sidebar.header("⚙️ Chart Settings")
metric_col = st.sidebar.selectbox(
    "Primary measure (numeric)", numeric_cols,
    index=numeric_cols.index(choose(numeric_cols, ["sales", "revenue", "amount", "profit"])) if numeric_cols and choose(numeric_cols, ["sales", "revenue", "amount", "profit"]) in numeric_cols else 0
) if numeric_cols else None
date_col = st.sidebar.selectbox("Trend date field", date_cols) if date_cols else None
category_options = cat_cols if cat_cols else df.columns.tolist()
category_col = st.sidebar.selectbox("Category / group field", category_options) if category_options else None
second_numeric = [c for c in numeric_cols if c != metric_col]
compare_col = st.sidebar.selectbox("Second numeric measure (optional)", second_numeric) if second_numeric else None

# ---------- KPIs ----------
st.subheader("Executive Overview")
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("Records", f"{len(filtered):,}")
with k2:
    st.metric(f"Total {metric_col}" if metric_col else "Numeric fields", f"{filtered[metric_col].sum():,.2f}" if metric_col else str(len(numeric_cols)))
with k3:
    st.metric(f"Average {metric_col}" if metric_col else "Columns", f"{filtered[metric_col].mean():,.2f}" if metric_col else str(len(df.columns)))
with k4:
    st.metric("Missing cells", f"{int(filtered.isna().sum().sum()):,}")

st.caption(f"Showing {len(filtered):,} of {len(df):,} records after filters.")
st.divider()

# ---------- Trend ----------
if date_col and metric_col:
    st.subheader("📅 Performance Over Time")
    trend = filtered.dropna(subset=[date_col]).copy()
    if not trend.empty:
        trend["Period"] = trend[date_col].dt.to_period("M").dt.to_timestamp()
        trend_data = trend.groupby("Period", as_index=False)[metric_col].sum().sort_values("Period")
        fig = px.line(trend_data, x="Period", y=metric_col, markers=True,
                      title=f"Monthly {metric_col}", template="plotly_white")
        fig.update_traces(line_width=3)
        fig.update_layout(height=390, margin=dict(l=20,r=20,t=55,b=20), hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No valid dates available for the selected date field.")

# ---------- Category charts ----------
if category_col and metric_col:
    left, right = st.columns(2)
    grouped = filtered.groupby(category_col, dropna=False)[metric_col].sum().reset_index()
    grouped[category_col] = grouped[category_col].astype(str)
    grouped = grouped.sort_values(metric_col, ascending=False).head(15)
    with left:
        st.subheader("🏆 Top Categories")
        fig = px.bar(grouped.sort_values(metric_col), x=metric_col, y=category_col,
                     orientation="h", text_auto=".2s", template="plotly_white",
                     title=f"{metric_col} by {category_col}")
        fig.update_layout(height=430, margin=dict(l=10,r=10,t=55,b=20))
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.subheader("🍩 Contribution Mix")
        pie_data = grouped.head(8)
        fig = px.pie(pie_data, names=category_col, values=metric_col, hole=.48,
                     title=f"Share by {category_col}", template="plotly_white")
        fig.update_layout(height=430, margin=dict(l=10,r=10,t=55,b=20))
        st.plotly_chart(fig, use_container_width=True)

# ---------- Relationship ----------
if metric_col and compare_col:
    st.subheader("🔗 Measure Relationship")
    scatter_df = filtered[[metric_col, compare_col] + ([category_col] if category_col else [])].dropna()
    if len(scatter_df) > 0:
        fig = px.scatter(scatter_df, x=metric_col, y=compare_col,
                         color=category_col if category_col and scatter_df[category_col].nunique() <= 15 else None,
                         opacity=.7, trendline="ols" if len(scatter_df) >= 3 else None,
                         title=f"{metric_col} vs {compare_col}", template="plotly_white")
        fig.update_layout(height=420)
        st.plotly_chart(fig, use_container_width=True)

# ---------- Distribution and correlation ----------
tab1, tab2, tab3 = st.tabs(["📊 Distribution", "🧩 Correlation", "🧾 Data Quality"])
with tab1:
    if metric_col:
        fig = px.histogram(filtered, x=metric_col, nbins=30, marginal="box",
                           title=f"Distribution of {metric_col}", template="plotly_white")
        fig.update_layout(height=420)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No numeric columns found for distribution analysis.")
with tab2:
    if len(numeric_cols) >= 2:
        corr = filtered[numeric_cols].corr(numeric_only=True)
        fig = px.imshow(corr, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r",
                        zmin=-1, zmax=1, title="Numeric Feature Correlation")
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("At least two numeric columns are needed for a correlation heatmap.")
with tab3:
    quality = pd.DataFrame({
        "Column": filtered.columns,
        "Data Type": [str(t) for t in filtered.dtypes],
        "Missing Values": [int(filtered[c].isna().sum()) for c in filtered.columns],
        "Unique Values": [int(filtered[c].nunique(dropna=True)) for c in filtered.columns]
    })
    st.dataframe(quality, use_container_width=True, hide_index=True)
    st.metric("Duplicate rows", f"{int(filtered.duplicated().sum()):,}")

# ---------- Data table and export ----------
with st.expander("View filtered data"):
    st.dataframe(filtered, use_container_width=True, height=350)

csv = filtered.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download filtered data as CSV", csv, "filtered_sales_data.csv", "text/csv")

st.divider()
st.caption("Data storytelling reminder: describe the trend, identify the strongest and weakest categories, explain possible business implications, and avoid claiming causation from correlation alone.")
