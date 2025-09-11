import streamlit as st
import pandas as pd
import io
from datetime import datetime
import pytz

st.set_page_config(page_title="Data Upload", layout="wide")

st.header("01 · Data Upload & Validation")

with st.expander("Expected schema (minimum)", expanded=False):
    st.write({
        "timezone": "Asia/Kuala_Lumpur",
        "frequency": "60min (example)",
        "required_columns": ["timestamp", "kW"],
        "optional_columns": ["kWh", "temp", "humidity", "is_holiday"]
    })

def validate_schema(df: pd.DataFrame) -> list[str]:
    """Lightweight validator for the scaffold.
    Returns a list of human-readable issues; empty list means pass.
    """
    issues = []
    required = {"timestamp", "kW"}
    missing = required - set(df.columns)
    if missing:
        issues.append(f"Missing required columns: {sorted(list(missing))}")
    # timestamp dtype
    try:
        ts = pd.to_datetime(df["timestamp"], errors="raise")
    except Exception:
        issues.append("'timestamp' column is not parseable as datetime")
        return issues
    # monotonicity & duplicates
    if ts.duplicated().any():
        issues.append("Duplicate timestamps detected")
    if not ts.is_monotonic_increasing:
        issues.append("Timestamps are not sorted ascending")
    # frequency check (rough)
    if len(ts) >= 3:
        inferred = pd.infer_freq(ts)
        if inferred is None:
            issues.append("Could not infer a regular frequency (gaps or irregular intervals)")
    return issues

uploaded = st.file_uploader("Upload CSV with columns: timestamp,kW,...", type=["csv"])
if uploaded is not None:
    df = pd.read_csv(uploaded)
    issues = validate_schema(df)
    if issues:
        st.error("Schema validation failed:")
        for i in issues:
            st.write("- ", i)
    else:
        st.success("Schema validation passed ✅")
        # store to session
        st.session_state["df"] = df
        st.write(df.head())

st.caption("Data is cached in session_state['df'] for other pages.")
