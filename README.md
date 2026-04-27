# Nursing Home Staffing Dashboard

## Overview

This Streamlit app provides an interactive dashboard for exploring curated nursing home staffing metrics stored in Amazon Athena. It connects to Athena, loads curated views into pandas DataFrames, and presents KPI cards, charts, tables, and sidebar filters for facility and state-level analysis. It represents the final visualization layer of the DEA healthcare data pipeline project. (See link to repo below.)

https://github.com/guymandev/dea-healthcare-project

The dashboard focuses on three main areas:

- **Facility & State Nurse Hours**
- **Nurse Hours per Patient**
- **Facility Workload** 

---

## Features

- Connects to **Amazon Athena** using `pyathena` and a cached Streamlit resource connection. 
- Loads curated data from the following Athena views:
  - `vw_facility_staffing_metrics_latest`
  - `vw_state_staffing_summary_latest`
  - `vw_facility_workload_latest` 
- Uses sidebar filters for:
  - state selection
  - facility-level detail selection. 
- Displays top-level KPI cards for:
  - total nurse hours per day
  - average nurse hours per patient
  - average residents per day
  - facility count. 
- Includes Plotly visualizations for:
  - facility nurse hours
  - state nurse hour totals
  - nurse hours per patient
  - workload proxy rankings. 

---

## Data Sources

The app queries curated Athena views in the healthcare analytics schema. The current SQL queries target:

- `healthcare_curated_db.vw_facility_staffing_metrics_latest`
- `healthcare_curated_db.vw_state_staffing_summary_latest`
- `healthcare_curated_db.vw_facility_workload_latest` :contentReference[oaicite:7]{index=7}

These views are expected to contain the latest curated facility-, state-, and workload-level staffing metrics produced by the upstream AWS data pipeline.

---

## Secrets and Configuration

This app requires AWS and Athena connection values to be set through Streamlit secrets.

For **local development**, place these values in:

```text
.streamlit/secrets.toml
```

For deployment on Streamlit Community Cloud, place the same values in the app’s Secrets section in the Streamlit Cloud UI.

The following values must be configured:

```
aws_access_key_id = "<AWS ACCESS KEY ID>"
aws_secret_access_key = "<AWS SECRET VALUE>"
aws_region = "<AWS REGION>"
s3_staging_dir = "<AWS S3 ATHENA FOLDER>"
schema_name = "<AWS SCHEMA FOR ATHENA CURATED QUERIES>"
work_group = "<AWS ATHENA WORK GROUP>"
```

The code reads these values from st.secrets when creating the Athena connection. schema_name and work_group default to healthcare_curated_db and primary if not explicitly provided, but it is still a good idea to set them directly for clarity and consistency across environments.

## Installation

```
pip install -r requirements.txt
```

## Running the app locally

```
streamlit run app.py
```

## Screenshots

![tab 1 top](image/streamlit-dashboard-1.png)

![tab 1 bottom](image/streamlit-dashboard-2.png)

![tab 2 top](image/streamlit-dashboard-3.png)

![tab 2 bottom](image/streamlit-dashboard-4.png)

![tab 3 top](image/streamlit-dashboard-5.png)

![tab 3 bottom](image/streamlit-dashboard-6.png)