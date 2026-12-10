#!/bin/sh
# Start FastAPI (internal :8000), wait for health, then Streamlit.
# Streamlit binds $PORT when the host provides one (Render), else 7860
# (Hugging Face Spaces / local Docker default).
set -e

STREAMLIT_PORT="${PORT:-7860}"

python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 &
API_PID=$!

# Wait up to ~60s for the API to answer
i=0
while [ $i -lt 30 ]; do
  if curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then
    echo "API healthy"
    break
  fi
  i=$((i+1))
  sleep 2
done

exec streamlit run ui/app.py \
  --server.address 0.0.0.0 \
  --server.port "$STREAMLIT_PORT" \
  --server.headless true \
  --browser.gatherUsageStats false
