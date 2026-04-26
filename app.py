import os
import pandas as pd
import plotly.express as px
import streamlit as st
from pyathena import connect
from pyathena.pandas.cursor import PandasCursor

st.set_page_config(
    page_title="Nursing Home Staffing Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("Nursing Home Staffing Dashboard")
st.caption("Latest curated staffing and facility metrics from Amazon Athena")

# -----------------------------
# Athena connection
# -----------------------------
@st.cache_resource
def get_athena_connection():
    # Prefer Streamlit secrets in deployed/local app.
    # You can also adapt this to use environment variables if you prefer.
    aws_access_key_id = st.secrets["aws_access_key_id"]
    aws_secret_access_key = st.secrets["aws_secret_access_key"]
    aws_region = st.secrets["aws_region"]
    s3_staging_dir = st.secrets["s3_staging_dir"]
    schema_name = st.secrets.get("schema_name", "healthcare_curated_db")
    work_group = st.secrets.get("work_group", "primary")
    
    session_kwargs = {
        "aws_access_key_id": aws_access_key_id,
        "aws_secret_access_key": aws_secret_access_key,
        "region_name": aws_region,
        "s3_staging_dir": s3_staging_dir,
        "schema_name": schema_name,
        "work_group": work_group,
        "cursor_class": PandasCursor,
    }
# Optional session token for temporary creds
    if "aws_session_token" in st.secrets:
        session_kwargs["aws_session_token"] = st.secrets["aws_session_token"]
    return connect(**session_kwargs)

@st.cache_data(ttl=600)
def run_query(sql: str) -> pd.DataFrame:
    conn = get_athena_connection()
    return pd.read_sql(sql, conn)
# -----------------------------
# Load data
# -----------------------------
facility_df = run_query("""
    SELECT *
    FROM healthcare_curated_db.vw_facility_staffing_metrics_latest
""")
state_df = run_query("""
    SELECT *
    FROM healthcare_curated_db.vw_state_staffing_summary_latest
""")
workload_df = run_query("""
    SELECT *
    FROM healthcare_curated_db.vw_facility_workload_latest
""")
# Defensive typing
numeric_cols = [
    "number_of_certified_beds",
    "avg_residents_per_day",
    "adjusted_total_nurse_staffing_hours_per_resident_per_day",
    "adjusted_rn_staffing_hours_per_resident_per_day",
    "estimated_total_nurse_hours_per_day",
    "nurse_hours_per_patient",
    "occupancy_proxy",
]
for col in numeric_cols:
    if col in facility_df.columns:
        facility_df[col] = pd.to_numeric(facility_df[col], errors="coerce")
for col in [
    "facility_count",
    "avg_certified_beds",
    "avg_residents_per_day",
    "avg_nurse_hours_per_patient",
    "total_nurse_hours_per_day",
]:
    if col in state_df.columns:
        state_df[col] = pd.to_numeric(state_df[col], errors="coerce")
for col in [
    "number_of_certified_beds",
    "avg_residents_per_day",
    "estimated_total_nurse_hours_per_day",
    "nurse_hours_per_patient",
    "occupancy_proxy",
    "workload_proxy",
]:
    if col in workload_df.columns:
        workload_df[col] = pd.to_numeric(workload_df[col], errors="coerce")
# -----------------------------
# Sidebar filters
# -----------------------------
st.sidebar.header("Filters")
state_options = sorted([x for x in facility_df["provider_state"].dropna().unique().tolist()])

# Debug 
# -------------------------
print(facility_df["provider_state"].value_counts().head(20))
print(facility_df.columns.tolist())  ## Verify column names/order
# -------------------------

selected_states = st.sidebar.multiselect(
    "State",
    options=state_options,
    default=state_options,
)
filtered_facility_df = facility_df[facility_df["provider_state"].isin(selected_states)].copy()
filtered_workload_df = workload_df[workload_df["provider_state"].isin(selected_states)].copy()
filtered_state_df = state_df[state_df["provider_state"].isin(selected_states)].copy()
facility_options = sorted(filtered_facility_df["provider_name"].dropna().unique().tolist())
selected_facility = st.sidebar.selectbox(
    "Facility detail",
    options=["All Facilities"] + facility_options,
    index=0,
)

st.sidebar.caption("Only affects the Facility detail table in Tab 2.")

if selected_facility != "All Facilities":
    detail_df = filtered_facility_df[filtered_facility_df["provider_name"] == selected_facility].copy()
else:
    detail_df = filtered_facility_df.copy()
# -----------------------------
# Top KPIs
# -----------------------------
kpi1 = filtered_facility_df["estimated_total_nurse_hours_per_day"].sum()
kpi2 = filtered_facility_df["nurse_hours_per_patient"].mean()
kpi3 = filtered_facility_df["avg_residents_per_day"].mean()
kpi4 = filtered_facility_df["provider_name"].nunique()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total nurse hours/day", f"{kpi1:,.1f}")
c2.metric("Avg nurse hours/patient", f"{kpi2:,.2f}")
c3.metric("Avg residents/day", f"{kpi3:,.1f}")
c4.metric("Facilities", f"{kpi4:,}")
# -----------------------------
# Tabs
# -----------------------------
tab1, tab2, tab3 = st.tabs([
    "Facility & State Nurse Hours",
    "Nurse Hours per Patient",
    "Facility Workload",
])
with tab1:
    st.subheader("Estimated total nurse hours by facility")
    chart_df = (
        filtered_facility_df[[
            "provider_name",
            "provider_state",
            "estimated_total_nurse_hours_per_day"
        ]]
        .sort_values("estimated_total_nurse_hours_per_day", ascending=False)
        .head(25)
    )
    fig1 = px.bar(
        chart_df,
        x="provider_name",
        y="estimated_total_nurse_hours_per_day",
        color="provider_state",
        labels={
            "provider_name": "Facility",
            "estimated_total_nurse_hours_per_day": "Estimated total nurse hours/day",
            "provider_state": "State",
        },
    )
    fig1.update_layout(xaxis_tickangle=-45, height=550)
    st.plotly_chart(fig1, use_container_width=True)

    st.subheader("State-level summary")
    fig2 = px.bar(
        filtered_state_df.sort_values("total_nurse_hours_per_day", ascending=False),
        x="provider_state",
        y="total_nurse_hours_per_day",
        labels={
            "provider_state": "State",
            "total_nurse_hours_per_day": "Total nurse hours/day",
        },
    )
    st.plotly_chart(fig2, use_container_width=True)
    with st.expander("Show state summary data"):
        st.dataframe(filtered_state_df, use_container_width=True)

with tab2:
    st.subheader("Nurse hours per patient")
    scatter_df = filtered_facility_df.dropna(
        subset=["avg_residents_per_day", "nurse_hours_per_patient"]
    ).copy()
    fig3 = px.scatter(
        scatter_df,
        x="avg_residents_per_day",
        y="nurse_hours_per_patient",
        color="provider_state",
        hover_data=["provider_name", "number_of_certified_beds", "occupancy_proxy"],
        labels={
            "avg_residents_per_day": "Average residents/day",
            "nurse_hours_per_patient": "Nurse hours per patient",
            "provider_state": "State",
        },
    )
    st.plotly_chart(fig3, use_container_width=True)
    st.subheader("Facility detail")
    st.dataframe(
        detail_df[[
            "provider_name",
            "provider_state",
            "number_of_certified_beds",
            "avg_residents_per_day",
            "nurse_hours_per_patient",
            "estimated_total_nurse_hours_per_day",
            "occupancy_proxy",
        ]].sort_values("nurse_hours_per_patient", ascending=False),
        use_container_width=True,
    )

with tab3:
    st.subheader("Highest workload proxy by facility")
    st.caption(
        "Workload proxy is a simple derived measure for this first version: "
        "higher residents/day combined with lower nurse-hours-per-patient yields a higher score."
    )
    workload_top = (
        filtered_workload_df
        .dropna(subset=["workload_proxy"])
        .sort_values("workload_proxy", ascending=False)
        .head(25)
    )
    fig4 = px.bar(
        workload_top,
        x="provider_name",
        y="workload_proxy",
        color="provider_state",
        hover_data=[
            "avg_residents_per_day",
            "estimated_total_nurse_hours_per_day",
            "nurse_hours_per_patient",
            "occupancy_proxy",
        ],
        labels={
            "provider_name": "Facility",
            "workload_proxy": "Workload proxy",
            "provider_state": "State",
        },
    )
    fig4.update_layout(xaxis_tickangle=-45, height=550)
    st.plotly_chart(fig4, use_container_width=True)
    st.subheader("Top workload facilities table")
    st.dataframe(workload_top, use_container_width=True)

