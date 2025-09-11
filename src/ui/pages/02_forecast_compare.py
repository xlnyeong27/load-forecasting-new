import streamlit as st
import pandas as pd

st.set_page_config(page_title="Forecast Comparison", layout="wide")
st.header("02 · Forecast Comparison (Scaffold)")

if "df" not in st.session_state:
    st.warning("No dataset found. Go to **01 · Data Upload** first.")
    st.stop()

df: pd.DataFrame = st.session_state["df"]
st.write("Dataset preview:", df.head())

st.info("This is a scaffold page. Later: run_all(models) -> small multiples + metrics + Recommended ✅.")
