import streamlit as st
from pathlib import Path

st.set_page_config(page_title="Load Forecasting", layout="wide")
st.title("Load Forecasting")
st.caption("Demo-driven scaffold: upload once, compare models, then drill down.")

st.markdown("""
**Pages**
1. **Data Upload** — load CSV, validate schema, cache dataset.  
2. **Forecast Comparison** — run (later) multiple models and compare errors.  
3. **Forecast Detail** — inspect one model (plots, error breakdown, peak events).  
""")

st.info(
    "Tip: Start on the left sidebar -> Pages -> 01_Data_Upload. "
    "This home page is just a landing overview."
)

# Cheap pointer to config
cfg_path = Path(__file__).resolve().parents[2] / 'configs' / 'data.yaml'
st.code(f"Config: {cfg_path}", language='bash')
