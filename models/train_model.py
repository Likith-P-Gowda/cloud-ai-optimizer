"""Train and persist the cloud CPU utilization regression model."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from config import (
    DATASET_PATH,
    FEATURE_COLUMNS,
    MODEL_PATH,
    TARGET_COLUMN,
)
from data.generate_dataset import save_dataset


def train_model(
    dataset_path: Path = DATASET_PATH,
    model_path: Path = MODEL_PATH,
    random_state: int = 42,
    n_estimators: int = 180,
) -> dict:
    """Train, evaluate, and save a Random Forest model and its metadata."""
    dataset_path = Path(dataset_path)
    model_path = Path(model_path)
    if not dataset_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {dataset_path}. Generate it with "
            "'python -m data.generate_dataset'."
        )

    data = pd.read_csv(dataset_path)
    required = FEATURE_COLUMNS + [TARGET_COLUMN]
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {', '.join(missing)}")
    if len(data) < 10:
        raise ValueError("At least 10 dataset rows are required to train the model.")

    features = data[FEATURE_COLUMNS]
    target = data[TARGET_COLUMN]
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=random_state
    )
    test_indices = x_test.index.tolist()
    model = RandomForestRegressor(
        n_estimators=n_estimators,
        max_depth=16,
        min_samples_leaf=2,
        n_jobs=-1,
        random_state=random_state,
    )
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)
    metrics = {
        "mae": float(mean_absolute_error(y_test, predictions)),
        "rmse": float(np.sqrt(mean_squared_error(y_test, predictions))),
        "r2": float(r2_score(y_test, predictions)),
        "train_rows": int(len(x_train)),
        "test_rows": int(len(x_test)),
        "dataset_rows": int(len(data)),
        "n_estimators": int(n_estimators),
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": model,
            "metrics": metrics,
            "feature_columns": FEATURE_COLUMNS,
            "target_column": TARGET_COLUMN,
            "test_indices": test_indices,
        },
        model_path,
    )
    metrics_path = model_path.with_name("model_metrics.json")
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def main() -> None:
    if not DATASET_PATH.exists():
        save_dataset()
    metrics = train_model()
    print(f"Saved trained model to {MODEL_PATH}")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
