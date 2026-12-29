"""Shared paths and defaults for the cloud performance demo."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
MODEL_DIR = PROJECT_ROOT / "models"
DATASET_PATH = DATA_DIR / "cloud_utilization.csv"
MODEL_PATH = MODEL_DIR / "saved_model.joblib"

FEATURE_COLUMNS = [
    "current_cpu",
    "ram",
    "network",
    "disk",
    "incoming_requests",
    "previous_cpu",
]
TARGET_COLUMN = "future_cpu"

CURRENT_CONFIGURATION = {
    "vcpu": 4,
    "ram_gb": 16,
    "replicas": 2,
}
