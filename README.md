---
title: PIA AI Dynamic Ticket Pricing
emoji: âœˆï¸
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# PIA AI Dynamic Ticket Pricing â€” Assignment 2 Phase 1

**Group:** Muhammad Araf (F24CSC039) Â· Iman Riaz (F24CSC043) Â· Mayur Shahani (F24CSC031) â€” Salim Habib University

**Submission guide:** see [PHASE1_README.md](PHASE1_README.md) for dataset, run steps and phase status.

---

# ?? PIA AI Dynamic Ticket Pricing — Revenue Management System

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.114-green?logo=fastapi)
![LightGBM](https://img.shields.io/badge/LightGBM-4.7-orange)
![Docker](https://img.shields.io/badge/Docker-Containerized-blue?logo=docker)
![AWS](https://img.shields.io/badge/AWS-EC2%20%2B%20RDS-orange?logo=amazonaws)
![MLflow](https://img.shields.io/badge/MLflow-DagsHub-blue?logo=mlflow)

---

## ?? Overview

A **production-grade, AI-powered dynamic ticket pricing system** built for Pakistan International Airlines (PIA). The system uses a trained **LightGBM machine learning model** to recommend revenue-maximizing ticket prices in real time, adjusting automatically to live market signals every 6 hours — with zero manual intervention.

> ?? *Assignment 2 Phase 1 submission by Muhammad Araf (F24CSC039), Iman Riaz (F24CSC043) and Mayur Shahani (F24CSC031), Salim Habib University. Based on an existing open-source dynamic-pricing project (see Original Author below), adapted and documented by our group. Not officially affiliated with PIA.*

---

## ?? How It Works

```
Live Market Signals (Fuel / FX / Competitors)
           ¦
           ?
     ETL Pipeline  --?  AWS RDS PostgreSQL (Cloud)
           ¦                   +--? SQLite (Local fallback)
           ?
   LightGBM ML Model  (versioned on DagsHub MLflow)
           ¦
           ?
  FastAPI Pricing Engine  --?  Streamlit Revenue Cockpit
           ¦
           ?
  EC2 Cron Autopilot (every 6 hours — fully automated)
```

---

## ??? System Architecture

| Layer | Technology | Purpose |
|:------|:-----------|:--------|
| **ML Model** | LightGBM + Scikit-learn | Demand prediction & price optimization |
| **Model Registry** | MLflow on DagsHub | Model versioning, `@champion` alias |
| **API** | FastAPI (Python) | REST endpoints for pricing recommendations |
| **UI** | Streamlit | Revenue Management Cockpit (analyst interface) |
| **Database** | AWS RDS PostgreSQL / SQLite | Pricing history & market signals |
| **ETL** | Python scrapers + loaders | Fuel, FX, competitor data ingestion |
| **Containerization** | Docker + Docker Compose | Isolated, portable environments |
| **CI/CD** | GitHub Actions | Auto build ? push ? deploy on every commit |
| **Cloud** | AWS EC2 (eu-north-1) | Production hosting |
| **Automation** | EC2 Cron (`cron_autopilot.sh`) | 6-hour pricing cycle, fully autonomous |
| **Data Versioning** | DVC | Track large data files via remote storage |

---

## ?? Key Features

- **Real-Time AI Pricing** — LightGBM model evaluates 108 price candidates per request and picks the revenue-maximizing price
- **Price Elasticity Simulator** — Interactive UI to visualize predicted demand vs. price curve for any route
- **Live Market Signals** — Automatically fetches petrol/diesel prices (OGRA), USD/PKR rate, and competitor prices daily
- **6-Hour Autopilot** — Cron job on EC2 scrapes ? loads ? reprices all routes every 6 hours autonomously
- **Resilient Database** — Graceful fallback from RDS ? SQLite if cloud DB is unreachable (3-second timeout)
- **MLOps Best Practices** — Model versioning, `@champion` alias-based serving, experiment tracking
- **Full CI/CD** — GitHub Actions pipeline: Docker build ? Docker Hub push ? EC2 deploy (avg ~5 min)
- **100% Test Coverage** — 9/9 API tests passing

---

## ?? Project Structure

```
AI-Dynamic-Ticket-Pricing/
¦
+-- api/                        # FastAPI backend
¦   +-- main.py                 # API entrypoint & route definitions
¦   +-- services.py             # Pricing engine, MLflow model loading
¦   +-- schemas.py              # Pydantic request/response models
¦   +-- tests/                  # API test suite (pytest)
¦
+-- ui/
¦   +-- app.py                  # Streamlit Revenue Management Cockpit
¦
+-- pricing_engine/
¦   +-- elasticity.py           # Price elasticity & demand curve logic
¦
+-- Data_load/
¦   +-- etl/                    # ETL pipeline (load to DB)
¦   +-- scrapers/               # Fuel price, FX rate, competitor scrapers
¦   +-- flights.csv.dvc         # Raw flight data (DVC tracked)
¦
+-- models/
¦   +-- train_demand_model.py   # LightGBM model training script
¦   +-- prepare_dataset.py      # Feature engineering pipeline
¦   +-- demand_model.pkl.dvc    # Trained model (DVC tracked)
¦   +-- feature_columns.pkl.dvc # Feature list (DVC tracked)
¦
+-- scheduler/
¦   +-- jobs.py                 # Batch reprice job logic
¦   +-- run_autopilot.py        # Full autopilot cycle runner
¦   +-- delta_check.py          # Check if signals changed before repricing
¦
+-- backtest/
¦   +-- simulate.py             # Historical backtest simulation
¦   +-- validate_vectorized.py  # Vectorized demand validation
¦
+-- scripts/
¦   +-- cron_autopilot.sh       # EC2 cron entry point (6-hour cycle)
¦   +-- ec2_health_check.py     # Health monitoring script
¦   +-- migrate_sqlite_to_rds.py# One-time SQLite to RDS migration
¦
+-- .github/workflows/
¦   +-- deploy.yml              # GitHub Actions CI/CD pipeline
¦
+-- Dockerfile.api              # Docker image for FastAPI
+-- Dockerfile.ui               # Docker image for Streamlit
+-- docker-compose.yml          # Local dev compose
+-- docker-compose.prod.yml     # Production compose (EC2)
+-- pyproject.toml              # Project dependencies & config
+-- requirements.txt            # Pinned production dependencies
+-- .env.example                # Environment variable template
```

---

## ?? Quick Start (Local Development)

### 1. Clone & Setup
```bash
git clone https://github.com/muhammad-araf/Ai-based-Airline-TIcket-Pricing.git
cd Ai-based-Airline-TIcket-Pricing

cp .env.example .env
# Fill in your values in .env
```

### 2. Install Dependencies
```bash
pip install uv
uv pip install -r requirements.txt
```

### 3. Run with Docker (Recommended)
```bash
docker-compose up --build
```
- API: `http://localhost:8000`
- UI:  `http://localhost:8501`
- Docs: `http://localhost:8000/docs`

---

## ?? API Endpoints

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET`  | `/health` | API health check (DB + model status) |
| `POST` | `/pricing/recommend` | Get AI price recommendation |
| `POST` | `/pricing/batch-reprice` | Reprice all routes at once |
| `GET`  | `/pricing/history/latest` | Last 10 batch pricing results |
| `GET`  | `/demand/at-price` | Predicted demand at a given price |
| `GET`  | `/signals/history` | Recent market signals log |

### Example Request
```bash
curl -X POST http://localhost:8000/pricing/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "route": "KHI-LHE",
    "flight_class": "Economy",
    "days_to_departure": 10,
    "total_seats": 180,
    "remaining_seats": 90
  }'
```

### Example Response
```json
{
  "route": "KHI-LHE",
  "flight_class": "Economy",
  "recommended_price": 16725.98,
  "expected_revenue": 1388867.33,
  "predicted_demand_ratio": 0.4613,
  "candidates_evaluated": 108,
  "competitor_data_is_real": true
}
```

---

## ?? Environment Variables

Copy `.env.example` to `.env` and fill in:

```env
# MLflow / DagsHub
MLFLOW_TRACKING_URI=https://dagshub.com/<user>/<repo>.mlflow
DAGSHUB_USERNAME=your_username
DAGSHUB_TOKEN=your_token

# Database (RDS or local SQLite fallback)
DATABASE_URL=postgresql://user:password@host:5432/dbname

# API URL (for Streamlit UI)
API_URL=http://localhost:8000
```

---

## ?? Running Tests

```bash
pytest api/tests/ -v
```

Expected: `9 passed ?`

---

## ?? ML Model Details

| Property | Value |
|:---------|:------|
| **Algorithm** | LightGBM (Gradient Boosted Trees) |
| **Task** | Demand ratio regression (0.0 to 1.0) |
| **Key Features** | Days to departure, seat occupancy, competitor prices, fuel cost, FX rate, holiday flag, route, class |
| **Constraint** | Monotonic: demand decreases as price increases |
| **Registry** | DagsHub MLflow — served via `@champion` alias |
| **Optimization** | Grid search over 108 price candidates, max expected revenue |

---

## ?? CI/CD Pipeline

```
git push ? GitHub Actions
    ¦
    +-- Build API Docker image ? push to Docker Hub
    +-- Build UI Docker image  ? push to Docker Hub
    +-- SSH into EC2 ? docker-compose pull ? docker-compose up -d
```

**Avg deployment time: ~5 minutes end-to-end**

---

## ??? Tech Stack

| Category | Tools |
|:---------|:------|
| **Language** | Python 3.11 |
| **ML** | LightGBM, Scikit-learn, Pandas, NumPy |
| **API** | FastAPI, Uvicorn, Pydantic |
| **UI** | Streamlit |
| **Database** | PostgreSQL (RDS), SQLite, SQLAlchemy |
| **MLOps** | MLflow, DagsHub, DVC |
| **DevOps** | Docker, Docker Compose, GitHub Actions |
| **Cloud** | AWS EC2, AWS RDS |
| **Testing** | Pytest |
| **Scraping** | BeautifulSoup, Playwright, Requests |

---

## ?? Author

**Original project author: Muneeb Khan**
- GitHub: [@Muneebkhan1457](https://github.com/Muneebkhan1457)
- LinkedIn: [linkedin.com/in/muneeb-khan](https://www.linkedin.com/in/muneeb-khan)

---

## ?? License

This project is for portfolio and educational purposes only.
