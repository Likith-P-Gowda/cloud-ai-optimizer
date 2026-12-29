"""Input validation and inference for future CPU utilization."""

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from config import FEATURE_COLUMNS, MODEL_PATH

BOUNDED_PERCENT_FIELDS = ("current_cpu", "ram", "network", "disk", "previous_cpu")


@lru_cache(maxsize=4)
def load_model(model_path: str = str(MODEL_PATH)) -> dict:
    """Load a persisted model once per process."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Trained model not found at {path}. Run "
            "'python -m models.train_model' to generate it."
        )
    bundle = joblib.load(path)
    if "model" not in bundle or bundle.get("feature_columns") != FEATURE_COLUMNS:
        raise ValueError(f"The model artifact at {path} has an invalid format.")
    return bundle


def validate_inputs(inputs: dict) -> dict:
    """Validate and normalize one prediction request."""
    missing = [name for name in FEATURE_COLUMNS if name not in inputs]
    if missing:
        raise ValueError(f"Missing prediction inputs: {', '.join(missing)}")

    normalized = {}
    for name in FEATURE_COLUMNS:
        try:
            value = float(inputs[name])
        except (TypeError, ValueError) as error:
            raise ValueError(f"{name.replace('_', ' ').title()} must be numeric.") from error
        if not pd.notna(value):
            raise ValueError(f"{name.replace('_', ' ').title()} must be a finite number.")
        if name in BOUNDED_PERCENT_FIELDS and not 0 <= value <= 100:
            raise ValueError(f"{name.replace('_', ' ').title()} must be between 0 and 100.")
        if name == "incoming_requests" and not 0 <= value <= 1000000:
            raise ValueError("Incoming requests must be between 0 and 1,000,000.")
        normalized[name] = value
    return normalized


def predict_cpu(inputs: dict, model_path: str = str(MODEL_PATH)) -> float:
    """Predict next-interval CPU utilization from the supplied metrics."""
    normalized = validate_inputs(inputs)
    bundle = load_model(model_path)
    row = pd.DataFrame([normalized], columns=bundle["feature_columns"])
    prediction = float(bundle["model"].predict(row)[0])
    return round(min(100.0, max(0.0, prediction)), 2)


def predict_many(data: pd.DataFrame, model_path: str = str(MODEL_PATH)):
    """Predict next-interval CPU utilization for multiple metric rows."""
    missing = [name for name in FEATURE_COLUMNS if name not in data.columns]
    if missing:
        raise ValueError(f"Missing prediction columns: {', '.join(missing)}")
    bundle = load_model(model_path)
    return bundle["model"].predict(data[bundle["feature_columns"]])
