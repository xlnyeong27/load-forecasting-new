# Load Forecasting

A focused, demo-driven project to:
1) compare multiple **load-forecasting** models on your historical data and **recommend** the best one, and
2) visualize **battery charging/discharging** scenarios using the same dataset.

Built for quick, weekly end-user demos and small, reliable increments.

---

## Goals (what “good” looks like)
- **Week 1:** upload data → **baseline forecast** + MAE/RMSE/MAPE.
- **Week 2:** **comparison grid** (baseline + ARIMA/Prophet), highlight best model.
- **Week 3:** **detail drill-down** (plots, error breakdown, peak events) + **auto-recommendation** JSON.
- **Week 4:** **battery single scenario** (SOC, shaving, savings).
- **Week 5:** **scenario compare** (2–3 strategies) + KPI cards.

---

## Quick start

```bash
# Python 3.11+
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip

# Minimal deps for the scaffold
pip install streamlit pandas numpy matplotlib pyyaml

# Run UI
streamlit run src/ui/app.py
```

> Tip: Add modeling libs later (statsmodels, prophet, scikit-learn) once the scaffold runs end-to-end.

---

## Data contract (minimum viable schema)
- **Columns**: `timestamp`, `kW` (or `kWh`), optional exogenous: `temp`, `humidity`, `is_holiday`, etc.
- **Timezone**: Asia/Kuala_Lumpur (UTC+8).
- **Frequency**: consistent (15-min, 30-min, or hourly).
- **Gaps**: allowed but flagged; offer resample + forward-fill toggle (UI).
- **Splits**: rolling or calendar split (e.g., last 4 weeks for validation).
- **Validation**: friendly errors (missing columns, bad freq, timezone).

---

## Repo structure (proposed)
```
load-forecasting/
├─ README.md
├─ configs/
│  ├─ data.yaml                 # schema, freq, tz, split policy
│  └─ battery/                  # (later) tariff, scenarios
├─ data/
│  ├─ sample/                   # tiny CSVs for tests/demos
│  └─ artifacts/                # saved forecasts/metrics (gitignored)
├─ src/
│  ├─ core/                     # (later) io.py, metrics.py, peak_events.py
│  ├─ forecasting/              # (later) interfaces.py, registry.py, models, orchestrator.py
│  ├─ battery/                  # (later) tariff.py, constraints.py, simulator.py
│  └─ ui/
│     ├─ app.py                 # Streamlit entry
│     └─ pages/
│        ├─ 01_data_upload.py
│        ├─ 02_forecast_compare.py
│        └─ 03_forecast_detail.py
└─ tests/                       # (later) unit tests
```
This initial commit only includes the **README**, `configs/data.yaml`, minimal **Streamlit** scaffold, and a **sample dataset**.

---

## Workflow (small, safe slices)
1. **Contracts first**: (later) `ForecastModel` protocol + registry + metrics.
2. **Vertical slice**: upload → **Baseline** forecast → metrics (demo 0.1).
3. **Add 2nd model** (ARIMA or Prophet) → **comparison grid** (demo 0.2).
4. **Detail mode** (tabs: Plots | Error | Peak events) + **rank_models()** (demo 0.3).
5. **Battery simulator**: single scenario → scenario compare (demos 0.4–1.0).

---

## Algorithms (initial set)
- **Baseline**: naïve; seasonal-naïve aligned to intraday/weekly seasonality.
- **ARIMA/SARIMAX**: linear dynamics; supports exogenous regressors and seasonality.
- **Prophet**: additive trend + seasonalities + holidays; robust to gaps.

Later extensions:
- Gradient boosting (e.g., XGBoost) with engineered lag features.
- RNNs (LSTM/GRU) for complex patterns.
- Probabilistic forecasts via quantiles (pinball loss).

**Exogenous features we can support early**: calendar (hour/weekday/holidays), weather (temp), and operational flags.

---

## Evaluation & recommendation
- **Point metrics**: MAE, RMSE, MAPE, sMAPE.
- **Stability**: per-segment errors (hour-of-day, weekday).
- **Recommendation**: primary = **MAPE**, tiebreaker = RMSE; add bias check (mean error).
- **Artifacts**: save `forecasts/<model>.csv` + `results/<run_id>.json` (chosen model, metrics, params).

---

## UI design (Streamlit)
- **Global upload context** (one dataset feeds all pages).
- **Forecasting**
  - **Comparison view**: small-multiples + metrics; **Recommended ✅** badge; click to zoom.
  - **Detail view**: tabs — *Plots*, *Error breakdown*, *Peak events*; link to simulate battery.
- **Battery scenarios** (later)
  - Single run: tariff + battery size/efficiency + strategy → overlays (load, charge/discharge, SOC).
  - Comparison: 2–3 strategies side-by-side + KPI cards (savings, MD shaved, cycles).

---

## References (starter list)
- Stephen Haben, Marcus Voss, William Holderbaum — *Core Concepts and Methods in Load Forecasting* (Open Access, 2023).
- Tao Hong — “Electric load forecasting: Fundamentals and best practices,” *International Journal of Forecasting* 32(3), 2016 (includes DOI: 10.1016/j.ijforecast.2015.11.011).
- Rob J. Hyndman, George Athanasopoulos — *Forecasting: Principles and Practice* (freely available online).
- `statsmodels` SARIMAX documentation & notebooks.
- Prophet (Meta) documentation and quick start guides.

---

## Copilot prompts (paste inside files as TODOs)
**`src/forecasting/interfaces.py`**
```
# TODO[Copilot]: Define Protocol ForecastModel with .fit(y, X=None, **params)->self
# and .predict(horizon, X_future=None)->pd.Series; include property .name.
```

**`src/forecasting/orchestrator.py`**
```
# TODO[Copilot]: Implement run_all(y, X, horizon, X_future, cfg)->dict
# returning forecasts + metrics; add rank_models(results, primary="mape", tie="rmse").
```

**`src/ui/pages/02_forecast_compare.py`**
```
# TODO[Copilot]: Render small-multiples plots with aligned y-limits + metrics table.
# Highlight best per metric; clicking a plot navigates with ?model=<name>.
```

**`src/ui/pages/03_forecast_detail.py`**
```
# TODO[Copilot]: Tabs: Plots | Error breakdown | Peak events.
# Provide dropdown to switch models + "Back to Comparison" link.
```
