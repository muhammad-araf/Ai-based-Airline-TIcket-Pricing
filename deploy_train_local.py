"""Run models/train_demand_model.py locally (no DagsHub).

The original script logs to MLflow and registers the winner in the
DagsHub registry. For the free-demo build we point MLflow at a local
SQLite store (MLFLOW_TRACKING_URI env) and patch mlflow.sklearn's
log_model/save_model to pass skops_trusted_types for XGBoost/LightGBM
(MLflow 3.x refuses to serialize them otherwise). The training logic,
models, monotonicity check and metrics are the project's own, unchanged.
"""
import os
import runpy
from pathlib import Path

os.environ.setdefault(
    "MLFLOW_TRACKING_URI",
    f"sqlite:///{Path(__file__).resolve().parent / 'mlflow_local.db'}",
)

import mlflow.sklearn  # noqa: E402

TRUSTED = [
    "xgboost.core.Booster",
    "xgboost.sklearn.XGBRegressor",
    "lightgbm.basic.Booster",
    "lightgbm.sklearn.LGBMRegressor",
    "numpy.dtype",
    "numpy.core.multiarray._reconstruct",
]

_orig_log_model = mlflow.sklearn.log_model
_orig_save_model = mlflow.sklearn.save_model


def _log_model(*args, **kwargs):
    kwargs.setdefault("skops_trusted_types", TRUSTED)
    try:
        return _orig_log_model(*args, **kwargs)
    except Exception as e:
        print(f"[deploy-train] log_model skipped ({type(e).__name__}: {e})")
        return None


def _save_model(*args, **kwargs):
    kwargs.setdefault("skops_trusted_types", TRUSTED)
    return _orig_save_model(*args, **kwargs)


mlflow.sklearn.log_model = _log_model
mlflow.sklearn.save_model = _save_model

if __name__ == "__main__":
    runpy.run_path(
        str(Path(__file__).resolve().parent / "models" / "train_demand_model.py"),
        run_name="__main__",
    )
