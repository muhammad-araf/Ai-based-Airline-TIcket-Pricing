# Hugging Face Spaces (Docker) — PIA Dynamic Pricing demo
# One container: FastAPI on :8000 (internal) + Streamlit on :7860 (public).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/home/user \
    API_URL=http://127.0.0.1:8000 \
    MLFLOW_TRACKING_URI=sqlite:////tmp/mlflow.db

# LightGBM needs libgomp on slim images
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 curl \
    && rm -rf /var/lib/apt/lists/*

# HF Spaces run as uid 1000
RUN useradd -m -u 1000 user
USER user
WORKDIR /home/user/app

COPY requirements-deploy.txt .
RUN pip install --user -r requirements-deploy.txt
ENV PATH="/home/user/.local/bin:$PATH"

COPY --chown=user:user api ./api
COPY --chown=user:user ui ./ui
COPY --chown=user:user pricing_engine ./pricing_engine
COPY --chown=user:user scheduler ./scheduler
COPY --chown=user:user models/demand_model.pkl models/feature_columns.pkl ./models/
COPY --chown=user:user Data_load/flight.db ./Data_load/flight.db
COPY --chown=user:user Data_load/etl ./Data_load/etl
COPY --chown=user:user Data_load/scrapers ./Data_load/scrapers
COPY --chown=user:user Data_load/raw ./Data_load/raw
COPY --chown=user:user start.sh ./
RUN chmod +x start.sh

EXPOSE 7860
CMD ["./start.sh"]
