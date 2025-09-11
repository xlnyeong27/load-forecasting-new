import streamlit as st

st.set_page_config(page_title="Forecast Detail", layout="wide")
st.header("03 · Forecast Detail (Scaffold)")

if "df" not in st.session_state:
    st.warning("No dataset found. Go to **01 · Data Upload** first.")
    st.stop()

model_name = st.query_params.get("model", ["Baseline"])[0] if hasattr(st, "query_params") else "Baseline"
st.write(f"Selected model: **{model_name}** (from ?model= query)")

tab1, tab2, tab3 = st.tabs(["Plots", "Error breakdown", "Peak events"])
with tab1:
    st.info("Plot goes here (historical vs forecast; confidence bands if available).")
with tab2:
    st.info("Error-by-segment table/heatmap goes here (hour-of-day, weekday).")
with tab3:
    st.info("Detected peak events + overlay goes here.")
