# Assignment 2 — Project Phase 1: Code Submission

**Project:** PIA AI Dynamic Ticket Pricing — Revenue Management System
**Group Members:** Muhammad Araf (F24CSC039), Iman Riaz (F24CSC043), Mayur Shahani (F24CSC031)
**University:** Salim Habib University
**Date:** 7 December 2026

## Links

- **Code (GitHub):** https://github.com/muhammad-araf/Ai-based-Airline-TIcket-Pricing
- **Dataset (Kaggle):** https://www.kaggle.com/datasets/shubhambathwal/flight-price-prediction

> Note: large data/model files are tracked with DVC (see the `*.dvc` pointer
> files) and versioned in the repository. The working dataset is prepared
> from the public Kaggle source using the steps below — the pipeline is
> fully reproducible from the submitted code.

> **Attribution:** This submission is based on an existing open-source dynamic-pricing project, adapted and documented by our group for Assignment 2 Phase 1 (dataset preparation, analysis, and submission packaging).

## What is in this ZIP

| Folder | Contents |
|---|---|
| `Data_load/` | Scrapers (fuel, FX, competitor), ETL loaders, Kaggle→PIA data preparation, ETL tests |
| `models/` | `prepare_dataset.py` (feature engineering), `train_demand_model.py` (5-model training) |
| `pricing_engine/` | `elasticity.py`, `guardrails.py`, `optimizer.py` |
| `api/` | FastAPI service (`main.py`, `services.py`, `schemas.py`) + pytest suite |
| `ui/` | Streamlit Revenue Management Cockpit (`app.py`) |
| `scheduler/` | Autopilot jobs, delta check, repricing loop |
| `backtest/` | Static-vs-AI pricing backtest simulator |
| `scripts/` | EC2 cron entry point, health check, SQLite→RDS migration |
| root | Dockerfiles, docker-compose (dev + prod), GitHub Actions workflow, `requirements.txt`, `pyproject.toml`, `.env.example`, DVC pointers |

## How to run

```bash
# 1) Configure
cp .env.example .env        # fill MLflow + DATABASE_URL values

# 2) Install dependencies (Python 3.11)
pip install uv
uv pip install -r requirements.txt

# 3) Build data + train model
uv run python Data_load/internal/prepare_internal_data.py   # Kaggle -> PIA-style data
uv run python Data_load/etl/load_internal_data.py           # load 15,000-row sample
uv run python models/prepare_dataset.py                     # feature engineering
uv run python models/train_demand_model.py                  # train + register champion

# 4) Run services (or: docker-compose up --build)
uv run uvicorn api.main:app --port 8000     # API + /docs
uv run streamlit run ui/app.py              # cockpit on :8501

# 5) Tests and backtest
pytest api/tests/ -v
uv run python backtest/simulate.py
```

## Phase 1 status (≈85% complete)

Implemented: data pipeline, feature engineering, 5-model training with
monotonicity gate, pricing engine with guardrails, REST API, Streamlit
cockpit, autopilot scheduler, backtest simulator, Docker + CI/CD.

Final phase: full metric evaluation (MAE/RMSE/R²/MAPE), cross-validation,
hyperparameter tuning, live competitor scraping, guardrail calibration,
deployment hardening. See the Phase 1 report (PDF/DOCX) for details.

*Educational project — not officially affiliated with PIA.*
