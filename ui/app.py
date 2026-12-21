"""
Streamlit dashboard for the PIA dynamic pricing MVP.

Two run modes, same numbers either way:

1. **API mode** (local / Docker): calls the FastAPI backend.
   Run the API first in a separate terminal:
       uv run uvicorn api.main:app --port 8000
   Then run this dashboard:
       uv run streamlit run ui/app.py

2. **In-process mode** (Streamlit Community Cloud, or any host with no
   separate API server): imports ``pricing_engine.engine`` directly and
   computes recommendations in this process from the committed model +
   demo database. Selected automatically when the API is unreachable,
   or forced with ``STREAMLIT_CLOUD=1`` / ``PRICING_MODE=local``.
   Force API mode with ``PRICING_MODE=api``.
"""
import os
import sys
import time
from pathlib import Path

import requests
import streamlit as st

# Make the repo root importable regardless of the working directory
# (Streamlit Cloud runs ui/app.py; pricing_engine lives at repo root).
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

API_BASE_URL = os.getenv("API_URL", "http://localhost:8000")

ROUTES = ["KHI-LHE", "KHI-ISB", "KHI-DXB", "LHE-ISB", "KHI-PEW"]
CLASSES = ["Economy", "Business"]


# ---------------------------------------------------------------------------
# Mode selection
# ---------------------------------------------------------------------------

def _probe_api() -> bool:
    try:
        resp = requests.get(f"{API_BASE_URL}/health", timeout=3)
        return resp.status_code == 200
    except Exception:
        return False


def use_local_engine() -> bool:
    """True -> compute in-process; False -> call the FastAPI backend."""
    forced = os.getenv("PRICING_MODE", "").strip().lower()
    if forced == "local":
        return True
    if forced == "api":
        return False
    if os.getenv("STREAMLIT_CLOUD") == "1":
        return True
    # Auto: API if reachable, otherwise in-process. Probed once per session.
    if "_api_reachable" not in st.session_state:
        st.session_state["_api_reachable"] = _probe_api()
    return not st.session_state["_api_reachable"]


@st.cache_resource(show_spinner=False)
def _engine():
    from pricing_engine import engine
    return engine


# ---------------------------------------------------------------------------
# Backend calls (API or in-process, identical payloads)
# ---------------------------------------------------------------------------

def get_json_response(resp):
    try:
        return resp.json()
    except ValueError:
        return None


def backend_health() -> dict:
    if use_local_engine():
        return _engine().check_health()
    return requests.get(f"{API_BASE_URL}/health", timeout=8).json()


def backend_recommend(route, flight_class, days_to_departure, total_seats, remaining_seats) -> dict:
    if use_local_engine():
        return _engine().get_price_recommendation(
            route, flight_class, days_to_departure, total_seats, remaining_seats
        )
    resp = requests.post(
        f"{API_BASE_URL}/pricing/recommend",
        json={
            "route": route,
            "flight_class": flight_class,
            "days_to_departure": days_to_departure,
            "total_seats": total_seats,
            "remaining_seats": remaining_seats,
        },
        timeout=30,
    )
    if resp.status_code != 200:
        data = get_json_response(resp)
        detail = data.get("detail") if isinstance(data, dict) else resp.text[:300]
        raise RuntimeError(detail or "Unknown error")
    return resp.json()


def backend_predict_demand(route, flight_class, days_to_departure, price):
    if use_local_engine():
        return _engine().get_demand_at_price(
            route, flight_class, days_to_departure, price
        )["predicted_demand_ratio"]
    resp = requests.post(
        f"{API_BASE_URL}/pricing/predict-demand-at-price",
        json={
            "route": route,
            "flight_class": flight_class,
            "days_to_departure": days_to_departure,
            "price": price,
        },
        timeout=30,
    )
    if resp.status_code != 200:
        return None
    return resp.json().get("predicted_demand_ratio", None)


def backend_batch_reprice() -> str:
    if use_local_engine():
        result = _engine().reprice_all_routes(trigger_reason="batch_trigger")
        return f"Batch repricing completed: {result['routes_repriced']} route/class combinations priced."
    resp = requests.post(f"{API_BASE_URL}/pricing/batch-reprice", timeout=300)
    data = get_json_response(resp)
    if data is None:
        raise RuntimeError(f"API returned non-JSON response ({resp.status_code}): {resp.text[:500]}")
    if resp.status_code != 200:
        raise RuntimeError(data.get("detail", "Batch reprice failed."))
    return data["message"]


def backend_trigger_etl() -> str:
    if use_local_engine():
        # In-process: run the same scraper jobs the API endpoint runs.
        # Needs the full local dependency set; on slim cloud installs the
        # import fails and we say so plainly instead of faking a refresh.
        try:
            from scheduler.jobs import run_fuel_job, run_competitor_job, run_fx_job
        except Exception as e:
            raise RuntimeError(
                "ETL refresh needs the full local/API setup (scraper "
                f"dependencies are not installed here: {e}). This demo "
                "uses the committed market-signals snapshot."
            )
        run_fuel_job()
        run_competitor_job()
        run_fx_job()
        return "All scrapers and ETL jobs completed successfully."
    resp = requests.post(f"{API_BASE_URL}/signals/trigger-etl", timeout=120).json()
    return resp["message"]


@st.cache_data(ttl=30, show_spinner=False)
def fetch_latest_prices():
    """Fetched with a 30-second cache so the table auto-refreshes."""
    if use_local_engine():
        return _engine().get_latest_price_history(limit=10)
    resp = requests.get(f"{API_BASE_URL}/pricing/history/latest", timeout=10)
    data = get_json_response(resp)
    if resp.status_code != 200:
        detail = data.get("detail") if isinstance(data, dict) else resp.text[:300]
        raise RuntimeError(detail or "Could not load latest price history.")
    return data or []


@st.cache_data(ttl=30, show_spinner=False)
def fetch_signals_history():
    """Fetched with a 30-second cache."""
    if use_local_engine():
        return _engine().get_signals_history(limit=20)
    resp = requests.get(f"{API_BASE_URL}/signals/history", timeout=10)
    data = get_json_response(resp)
    if resp.status_code != 200:
        detail = data.get("detail") if isinstance(data, dict) else resp.text[:300]
        raise RuntimeError(detail or "Could not load market signals history.")
    return data or []


def render_latest_price_table():
    try:
        latest_prices = fetch_latest_prices()
    except Exception as e:
        st.warning(f"Could not load latest batch prices: {e}")
        return

    if not latest_prices:
        st.info("No batch repricing history yet. Click **Reprice ALL Routes** to generate your first batch.")
        return

    rows = []
    for item in latest_prices:
        rows.append({
            "Route": item["route"],
            "Class": item["flight_class"],
            "Recommended Price (PKR)": round(item["price"], 2),
            "Expected Revenue (PKR)": round(item["expected_revenue"], 2) if item["expected_revenue"] is not None else None,
            "Predicted Demand (%)": round(item["predicted_demand_ratio"] * 100, 2) if item["predicted_demand_ratio"] is not None else None,
            "Updated At": item["recorded_at"],
        })
    st.dataframe(rows, hide_index=True, use_container_width=True)


def render_signals_history_table():
    try:
        signals = fetch_signals_history()
    except Exception as e:
        st.warning(f"Could not load market signals: {e}")
        return

    if not signals:
        st.info("No market signals recorded yet.")
        return

    rows = []
    for item in signals:
        rows.append({
            "Signal Type": item.get("signal_type"),
            "Route": item.get("route") or "GLOBAL",
            "Value": item.get("value"),
            "Recorded Date": item.get("recorded_date"),
        })
    st.dataframe(rows, hide_index=True, use_container_width=True)


# ---------------------------------------------------------------------------
# Page layout
# ---------------------------------------------------------------------------

st.set_page_config(page_title="PIA Dynamic Pricing Cockpit", layout="wide")
st.title("PIA Dynamic Pricing — Revenue Management Cockpit")

# --- Sidebar: backend health check ---
with st.sidebar:
    st.header("System Status")
    local_mode = use_local_engine()
    try:
        health = backend_health()
        if local_mode:
            st.success("Mode: In-process engine (no API server)")
        elif health["status"] == "ok":
            st.success("API: Connected")
        else:
            st.warning("API: Degraded")
        st.write(f"Database: {'✅ OK' if health['database_connected'] else '❌ Unavailable'}")
        st.write(f"Model loaded: {'✅ OK' if health['model_loaded'] else '❌ Unavailable'}")
    except requests.exceptions.Timeout:
        st.warning("API Timeout: The local API is busy or loading the MLflow model...")
        st.stop()
    except requests.exceptions.ConnectionError:
        # API vanished mid-session: fall back to the in-process engine.
        st.session_state["_api_reachable"] = False
        st.rerun()

    st.divider()
    if st.button("🔄 Trigger Manual ETL Refresh"):
        with st.spinner("Running scrapers..."):
            try:
                message = backend_trigger_etl()
                st.success(message)
            except Exception as e:
                st.error(f"ETL trigger failed: {e}")

    st.divider()
    # Manual cache-clear button so users can force a refresh anytime
    if st.button("🗑️ Clear Data Cache"):
        fetch_latest_prices.clear()
        fetch_signals_history.clear()
        st.success("Cache cleared — data will reload on next render.")
        st.rerun()

tab1, tab2, tab3 = st.tabs(["Live Pricing", "Elasticity Simulator", "Market Signals"])

# ---------------------------------------------------------------------------
# Tab 1: Live Pricing Dashboard
# ---------------------------------------------------------------------------
with tab1:
    st.subheader("Get Price Recommendation")
    col1, col2, col3 = st.columns(3)
    with col1:
        route = st.selectbox("Route", ROUTES)
        flight_class = st.selectbox("Class", CLASSES)
    with col2:
        days_to_departure = st.slider("Days to Departure", 0, 90, 10)
        total_seats = st.number_input("Total Seats", value=180, min_value=1)
    with col3:
        remaining_seats = st.number_input("Remaining Seats", value=90, min_value=0, max_value=total_seats)

    if st.button("Get Recommended Price", type="primary"):
        with st.spinner("Optimizing price..."):
            try:
                data = backend_recommend(
                    route, flight_class, days_to_departure, total_seats, remaining_seats
                )
                m1, m2, m3 = st.columns(3)
                m1.metric("Recommended Price", f"{data['recommended_price']:,.0f} PKR")
                m2.metric("Expected Revenue", f"{data['expected_revenue']:,.0f} PKR")
                m3.metric("Predicted Demand", f"{data['predicted_demand_ratio'] * 100:.1f}%")
                if data["competitor_data_is_real"]:
                    st.caption("✅ Priced with real competitor data")
                else:
                    st.caption("⚠️ No real competitor data for this route — price based on guardrails only")
            except Exception as e:
                st.error(f"Request failed: {e}")

    st.divider()

    # Batch reprice button
    if st.button("🔁 Reprice ALL Routes (Batch)"):
        st.info("Repricing in progress… This may take a few minutes as it re-scrapes live competitor and fuel data.")
        with st.spinner("Running full repricing cycle..."):
            try:
                message = backend_batch_reprice()
                st.success(message)
                # Clear the cache so the table below immediately shows new data
                fetch_latest_prices.clear()
                time.sleep(0.5)          # give the DB a moment to flush
                st.rerun()               # forces a full re-render with fresh data
            except Exception as e:
                st.error(f"Batch reprice failed: {e}")

    # Always-visible latest prices table (auto-refreshes every 30 s via cache TTL)
    st.subheader("Latest Batch Recommended Prices")
    render_latest_price_table()

# ---------------------------------------------------------------------------
# Tab 2: Elasticity Simulator
# ---------------------------------------------------------------------------
with tab2:
    st.subheader("Price Elasticity Simulator")
    st.caption("See how predicted demand changes as price varies, for a fixed route/context.")
    sim_route = st.selectbox("Route", ROUTES, key="sim_route")
    sim_class = st.selectbox("Class", CLASSES, key="sim_class")
    sim_days = st.slider("Days to Departure", 0, 90, 10, key="sim_days")

    if st.button("Run Simulation"):
        prices = list(range(5000, 100000, 5000))
        demands = []
        with st.spinner("Simulating..."):
            for price in prices:
                try:
                    demands.append(backend_predict_demand(sim_route, sim_class, sim_days, price))
                except Exception:
                    demands.append(None)
        st.line_chart({"price": prices, "predicted_demand": demands}, x="price", y="predicted_demand")

# ---------------------------------------------------------------------------
# Tab 3: Market Signal Monitor
# ---------------------------------------------------------------------------
with tab3:
    st.subheader("Market Signals — Live")
    from live_signals import fetch_live_signals

    @st.cache_data(ttl=900, show_spinner="Fetching live market signals...")
    def _live():
        return fetch_live_signals()

    c1, c2 = st.columns([3, 1])
    with c2:
        if st.button("🔄 Refresh live data now"):
            _live.clear()
            st.rerun()
    live = _live()
    with c1:
        st.caption(f"Fetched at {live['fetched_at']} · auto-refreshes every 15 minutes · "
                   "USD/PKR and fuel prices are fetched live from public sources.")
    if live["errors"]:
        st.warning("⚠️ Live fetch failed for: " + "; ".join(live["errors"]) +
                   " — showing what could be fetched; do not present missing values as live.")
    cols = st.columns(len(live["rows"]) or 1)
    for col, row in zip(cols, live["rows"]):
        val = f"{row['value']:,.2f}" if isinstance(row["value"], (int, float)) else str(row["value"])
        col.metric(row["signal"], val, help=f"{row['unit']} · {row['source']} · {row['source_date']}")
        col.caption(f"{row['status']} · {row['unit']}\n{row['source']}\n{row['source_date']}")
    st.divider()
    st.subheader("Competitor fares — simulated snapshot (not live)")
    st.caption("No free live airline-fare API exists, so competitor fares below are the last "
               "simulated snapshot from the database, labelled honestly. Edit a fare to "
               "override it for this session.")
    try:
        sig = fetch_signals_history()
        comp = [s for s in sig if str(s.get("signal_type", "")).startswith("competitor")]
        if comp:
            edited = st.data_editor(
                [{"Route": s.get("route"), "Signal": s.get("signal_type"),
                  "Fare (PKR)": s.get("value"), "Snapshot date": s.get("recorded_date"),
                  "Status": "SIMULATED"} for s in comp],
                hide_index=True, use_container_width=True, key="comp_editor")
            st.caption(f"{len(edited)} competitor fares · snapshot, not real-time.")
    except Exception as e:
        st.warning(f"Competitor snapshot unavailable: {e}")
    st.divider()
    st.subheader("Autopilot Log (database history)")
    render_signals_history_table()
