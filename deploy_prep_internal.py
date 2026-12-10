"""Deploy-prep runner: build PIA-style internal dataset from local Kaggle CSVs.

Uses the project's own transform functions from
Data_load/internal/prepare_internal_data.py, but reads economy.csv /
business.csv from a local folder instead of kagglehub (Kaggle API needs
an account token). Source CSVs: Kaggle "Flight Price Prediction"
(shubhambathwal/flight-price-prediction), fetched from a public GitHub
mirror of the same files. Seeds fixed (42) for reproducibility.
"""
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "Data_load" / "internal"))

import prepare_internal_data as pid  # noqa: E402

random.seed(42)
np.random.seed(42)

SRC_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/kaggle-flight")

raw_df = pid.load_raw_dataset(SRC_DIR)
pia_df = pid.transform_to_pia_style(raw_df)

pid.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
pia_df.to_csv(pid.OUTPUT_FILE, index=False)
print(f"Saved {len(pia_df)} PIA-style internal records to {pid.OUTPUT_FILE}")
print(pia_df.head())
print(pia_df["route"].value_counts().to_dict())
print(pia_df["flight_class"].value_counts().to_dict())
