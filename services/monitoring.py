"""Simulated cloud metric snapshots sourced from generated workload data."""

import pandas as pd

from config import DATASET_PATH


def load_history(path=DATASET_PATH, limit: int = 48) -> pd.DataFrame:
    """Load recent synthetic workload rows for charts."""
    if not path.exists():
        raise FileNotFoundError(
            f"Synthetic dataset not found at {path}. Run "
            "'python -m data.generate_dataset' first."
        )
    data = pd.read_csv(path)
    if data.empty:
        raise ValueError(f"Synthetic dataset at {path} contains no rows.")
    return data.tail(limit).reset_index(drop=True).copy()


def get_snapshot(history: pd.DataFrame, seed: int = 7) -> dict:
    """Select a reproducible simulated snapshot and derive response/status."""
    if history.empty:
        raise ValueError("Cannot create a monitoring snapshot from empty history.")
    row = history.iloc[seed % len(history)]
    response_ms = round(
        65 + row["current_cpu"] * 2.2 + row["ram"] * 0.45
        + row["incoming_requests"] / 260, 1
    )
    if row["current_cpu"] >= 85 or row["ram"] >= 90:
        status = "At risk"
    elif row["current_cpu"] >= 70 or response_ms >= 250:
        status = "Degraded"
    else:
        status = "Healthy"
    return {
        "cpu": float(row["current_cpu"]),
        "ram": float(row["ram"]),
        "network": float(row["network"]),
        "disk": float(row["disk"]),
        "incoming_requests": int(row["incoming_requests"]),
        "response_ms": response_ms,
        "status": status,
        "previous_cpu": float(row["previous_cpu"]),
    }
