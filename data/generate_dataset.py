"""Create a reproducible synthetic cloud workload dataset."""

from pathlib import Path

import numpy as np
import pandas as pd

from config import DATASET_PATH


def generate_dataset(
    rows: int = 6000, random_state: int = 42
) -> pd.DataFrame:
    """Generate workload snapshots and their next-interval CPU utilization."""
    if rows < 1:
        raise ValueError("rows must be a positive integer.")

    rng = np.random.default_rng(random_state)
    workload = rng.choice(
        ["steady", "bursty", "quiet"], size=rows, p=[0.58, 0.24, 0.18]
    )
    workload_bias = np.select(
        [workload == "bursty", workload == "quiet"], [18.0, -12.0], default=0.0
    )
    demand = np.clip(rng.gamma(shape=3.0, scale=12.0, size=rows) + workload_bias, 0, 100)

    current_cpu = np.clip(demand + rng.normal(0, 8, rows), 1, 100)
    previous_cpu = np.clip(
        current_cpu + rng.normal(0, 11, rows) - workload_bias * 0.15, 0, 100
    )
    ram = np.clip(18 + current_cpu * 0.57 + rng.normal(0, 10, rows), 5, 100)
    network = np.clip(
        8 + demand * 0.62 + rng.normal(0, 12, rows), 0, 100
    )
    disk = np.clip(12 + demand * 0.32 + rng.normal(0, 13, rows), 0, 100)
    incoming_requests = np.clip(
        (demand * 42 + rng.gamma(2.0, 170.0, rows)).round(), 20, 12000
    ).astype(int)

    request_pressure = np.clip(incoming_requests / 120.0, 0, 100)
    future_cpu = (
        0.43 * current_cpu
        + 0.17 * previous_cpu
        + 0.16 * request_pressure
        + 0.11 * ram
        + 0.05 * network
        + 0.04 * disk
        + workload_bias * 0.16
        + rng.normal(0, 5.0, rows)
    )
    future_cpu = np.clip(future_cpu, 0, 100)

    return pd.DataFrame(
        {
            "current_cpu": current_cpu.round(2),
            "ram": ram.round(2),
            "network": network.round(2),
            "disk": disk.round(2),
            "incoming_requests": incoming_requests,
            "previous_cpu": previous_cpu.round(2),
            "future_cpu": future_cpu.round(2),
        }
    )


def save_dataset(
    path: Path = DATASET_PATH, rows: int = 6000, random_state: int = 42
) -> pd.DataFrame:
    """Generate the dataset and write it to CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    dataset = generate_dataset(rows=rows, random_state=random_state)
    dataset.to_csv(path, index=False)
    return dataset


if __name__ == "__main__":
    generated = save_dataset()
    print(f"Generated {len(generated):,} synthetic records at {DATASET_PATH}")
