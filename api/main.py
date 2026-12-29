"""FastAPI endpoints backed by the existing CloudPulse Python services."""

import json
import threading
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import CURRENT_CONFIGURATION, DATASET_PATH, MODEL_DIR
from services.cloud_monitoring import fetch_cloudwatch_cpu
from services.cost_analysis import estimate_cost
from services.hardware_monitor import detect_hardware
from services.model_compatibility import (
    MODEL_CATALOG,
    hardware_upgrade_suggestions,
    recommend_models,
)
from services.monitoring import get_snapshot, load_history
from services.ollama import get_installed_models
from services.optimization import recommend_configuration
from services.prediction import predict_cpu, predict_many

app = FastAPI(
    title="CloudPulse AI API",
    version="1.0.0",
    description="Local hardware telemetry and existing Python ML services.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

_history: deque = deque(maxlen=240)
_history_lock = threading.Lock()


class PredictionInput(BaseModel):
    current_cpu: float = Field(ge=0, le=100)
    ram: float = Field(ge=0, le=100)
    network: float = Field(ge=0, le=100)
    disk: float = Field(ge=0, le=100)
    incoming_requests: int = Field(ge=0, le=1_000_000)
    previous_cpu: float = Field(ge=0, le=100)


class ConfigurationInput(BaseModel):
    predicted_cpu: float = Field(ge=0, le=100)
    ram: float = Field(ge=0, le=100)
    incoming_requests: int = Field(ge=0, le=1_000_000)


class HardwareProfile(BaseModel):
    source: str = "MANUAL user-provided hardware profile"
    cpu_name: str = "Manual CPU configuration"
    cpu_cores: int = Field(ge=1, le=256)
    cpu_threads: int = Field(ge=1, le=512)
    total_ram_gb: float = Field(ge=1, le=2048)
    available_ram_gb: float = Field(ge=0, le=2048)
    total_storage_gb: float = Field(default=500, ge=1, le=100_000)
    available_storage_gb: float = Field(ge=0, le=100_000)
    operating_system: str = "Not specified"
    gpu_name: Optional[str] = None
    gpu_total_vram_gb: Optional[float] = Field(default=None, ge=0, le=2048)
    gpu_free_vram_gb: Optional[float] = Field(default=None, ge=0, le=2048)
    gpu_used_vram_gb: Optional[float] = Field(default=None, ge=0, le=2048)
    gpu_utilization_percent: Optional[float] = Field(default=None, ge=0, le=100)


class ModelQuery(BaseModel):
    hardware: HardwareProfile
    categories: List[str] = Field(default_factory=list)
    search: str = ""
    maximum_parameters_b: Optional[float] = Field(default=None, gt=0, le=1000)
    context_tokens: int = Field(default=8192, ge=1, le=32768)
    gpu_friendly_only: bool = False
    cpu_friendly_only: bool = False
    sort: str = "compatibility"


class CloudWatchQuery(BaseModel):
    region: str
    instance_id: str
    profile_name: str = ""


def _hardware_sample() -> Dict[str, Any]:
    hardware = _detect_hardware()
    sample = {
        **hardware,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with _history_lock:
        _history.append(sample)
        history = list(_history)
    sample["history_count"] = len(history)
    return sample


def _detect_hardware() -> Dict[str, Any]:
    try:
        return detect_hardware()
    except (RuntimeError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


def _hardware_history() -> List[Dict[str, Any]]:
    with _history_lock:
        return list(_history)


def _synthetic_snapshot() -> Dict[str, Any]:
    history = _load_dataset(6000)
    seed = int(time.time() // 6)
    snapshot = get_snapshot(history, seed)
    return {"source": "SIMULATED generated workload dataset", **snapshot}


def _load_dataset(limit: int) -> pd.DataFrame:
    try:
        return load_history(DATASET_PATH, limit=limit)
    except (FileNotFoundError, ValueError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


def _predict(snapshot: Dict[str, Any]) -> float:
    try:
        return predict_cpu(
            {
                "current_cpu": snapshot["cpu"],
                "ram": snapshot["ram"],
                "network": snapshot["network"],
                "disk": snapshot["disk"],
                "incoming_requests": snapshot["incoming_requests"],
                "previous_cpu": snapshot["previous_cpu"],
            }
        )
    except (FileNotFoundError, ValueError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


def _prediction_summary(predicted: float, ram: float) -> Dict[str, str]:
    if predicted >= 85:
        status, risk = "High overload risk", "High"
    elif predicted >= 70 or ram >= 85:
        status, risk = "Elevated load", "Medium"
    else:
        status, risk = "Within operating range", "Low"
    return {"performance_status": status, "risk_level": risk}


def _configuration(predicted_cpu: float, ram: float, requests: int) -> Dict[str, Any]:
    try:
        return recommend_configuration(
            predicted_cpu, ram, requests, CURRENT_CONFIGURATION
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


def _costs(snapshot: Dict[str, Any], configuration: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return estimate_cost(
            CURRENT_CONFIGURATION, configuration["suggested"], snapshot
        )
    except (KeyError, ValueError, TypeError) as error:
        raise HTTPException(status_code=500, detail="Could not estimate simulated costs.") from error


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "CloudPulse AI API"}


@app.get("/api/hardware")
def hardware() -> Dict[str, Any]:
    return _detect_hardware()


@app.get("/api/overview")
def overview() -> Dict[str, Any]:
    host = _detect_hardware()
    snapshot = _synthetic_snapshot()
    predicted = _predict(snapshot)
    configuration = _configuration(
        predicted, snapshot["ram"], snapshot["incoming_requests"]
    )
    return {
        "hardware": host,
        "workload": snapshot,
        "prediction": {
            "predicted_cpu": predicted,
            "source": "SIMULATED workload · existing Random Forest",
            **_prediction_summary(predicted, snapshot["ram"]),
        },
        "configuration": configuration,
        "costs": _costs(snapshot, configuration),
        "model_dataset_rows": len(_load_dataset(6000)),
    }


@app.get("/api/monitoring")
def monitoring() -> Dict[str, Any]:
    sample = _hardware_sample()
    return {
        "source": sample["source"],
        "sample": sample,
        "history": _hardware_history(),
        "cloud_status": "No real cloud connection configured. Displaying local hardware metrics.",
    }


@app.post("/api/predictions")
def create_prediction(inputs: PredictionInput) -> Dict[str, Any]:
    values = inputs.model_dump()
    try:
        predicted = predict_cpu(values)
    except (FileNotFoundError, ValueError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    configuration = _configuration(
        predicted, values["ram"], values["incoming_requests"]
    )
    costs = _costs(
        {
            "cpu": values["current_cpu"],
            "ram": values["ram"],
            "network": values["network"],
            "disk": values["disk"],
        },
        configuration,
    )
    return {
        "predicted_cpu": predicted,
        "source": "Existing saved Random Forest · user-provided workload",
        **_prediction_summary(predicted, values["ram"]),
        "configuration": configuration,
        "costs": costs,
        "inputs": values,
    }


@app.get("/api/predictions/history")
def prediction_history() -> Dict[str, Any]:
    data = _load_dataset(48)
    try:
        predictions = predict_many(data)
    except (FileNotFoundError, ValueError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    rows = []
    start = max(0, len(_load_dataset(6000)) - len(data))
    for index, (_, row) in enumerate(data.iterrows()):
        rows.append(
            {
                "sample": start + index + 1,
                "current_cpu": float(row["current_cpu"]),
                "actual_cpu": float(row["future_cpu"]),
                "predicted_cpu": round(float(predictions[index]), 2),
                "ram": float(row["ram"]),
                "network": float(row["network"]),
                "disk": float(row["disk"]),
            }
        )
    return {
        "source": "SIMULATED generated workload dataset",
        "rows": rows,
    }


@app.get("/api/performance")
def performance() -> Dict[str, Any]:
    metrics_path = MODEL_DIR / "model_metrics.json"
    if not metrics_path.exists():
        raise HTTPException(
            status_code=503,
            detail="Model evaluation metrics are missing. Run python -m models.train_model.",
        )
    try:
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise HTTPException(status_code=503, detail="Model metrics could not be read.") from error
    return {
        "metrics": metrics,
        "history": prediction_history()["rows"],
        "algorithm": "RandomForestRegressor",
        "model_artifact": "models/saved_model.joblib",
        "source": "Held-out evaluation and generated synthetic workload",
    }


@app.post("/api/configuration")
def configuration(inputs: ConfigurationInput) -> Dict[str, Any]:
    result = _configuration(
        inputs.predicted_cpu, inputs.ram, inputs.incoming_requests
    )
    return {
        **result,
        "costs": _costs(
            {"cpu": inputs.predicted_cpu, "ram": inputs.ram, "network": 0, "disk": 0},
            result,
        ),
        "source": "Rule-based simulated capacity guidance",
    }


@app.get("/api/costs")
def cost_analytics() -> Dict[str, Any]:
    data = _load_dataset(36)
    try:
        predictions = predict_many(data)
    except (FileNotFoundError, ValueError, OSError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    trend = []
    for index, (_, row) in enumerate(data.iterrows()):
        workload = {
            "cpu": float(row["current_cpu"]),
            "ram": float(row["ram"]),
            "network": float(row["network"]),
            "disk": float(row["disk"]),
            "incoming_requests": int(row["incoming_requests"]),
        }
        recommendation = _configuration(
            float(predictions[index]),
            workload["ram"],
            workload["incoming_requests"],
        )
        cost = _costs(workload, recommendation)
        trend.append(
            {
                "sample": index + 1,
                "current_monthly": cost["current_monthly"],
                "optimized_monthly": cost["recommended_monthly"],
                "predicted_cpu": round(float(predictions[index]), 2),
            }
        )
    current = trend[-1]
    latest_snapshot = {
        "cpu": float(data.iloc[-1]["current_cpu"]),
        "ram": float(data.iloc[-1]["ram"]),
        "network": float(data.iloc[-1]["network"]),
        "disk": float(data.iloc[-1]["disk"]),
    }
    latest_recommendation = _configuration(
        float(predictions[-1]),
        latest_snapshot["ram"],
        int(data.iloc[-1]["incoming_requests"]),
    )
    return {
        "source": "SIMULATED estimate · generated workload · not billing data",
        "current_monthly": current["current_monthly"],
        "optimized_monthly": current["optimized_monthly"],
        "potential_savings": max(
            0, round(current["current_monthly"] - current["optimized_monthly"], 2)
        ),
        "efficiency": _costs(latest_snapshot, latest_recommendation)["efficiency"],
        "rates": "$18/vCPU-month + $5/GB RAM-month per replica (illustrative)",
        "history": trend,
    }


@app.get("/api/insights")
def insights() -> Dict[str, Any]:
    history = _hardware_history()
    if not history:
        _hardware_sample()
        history = _hardware_history()
    current = history[-1]
    observations: List[Dict[str, str]] = []

    def add(
        severity: str, metric: str, title: str, explanation: str, evidence: str,
        action: str, source: str = "REAL local measurement",
    ) -> None:
        observations.append(
            {
                "severity": severity,
                "metric": metric,
                "title": title,
                "explanation": explanation,
                "evidence": evidence,
                "action": action,
                "source": source,
            }
        )

    cpu = float(current["cpu_utilization_percent"])
    ram = float(current["ram_utilization_percent"])
    disk = float(current["disk_utilization_percent"])
    if cpu >= 85:
        add("high", "CPU", "Local CPU headroom is low", "The host is under sustained processor pressure.", f"{cpu:.1f}% CPU utilization", "Inspect active processes or move compute-heavy work.")
    elif cpu >= 70:
        add("medium", "CPU", "Local CPU utilization is elevated", "The current sample is approaching a high-utilization range.", f"{cpu:.1f}% CPU utilization", "Watch the next samples before starting additional workloads.")
    if ram >= 88 or current["available_ram_gb"] < 2:
        add("high", "RAM", "System memory may constrain local inference", "Available host RAM is limited for model weights, context cache, and the operating system.", f'{ram:.1f}% used · {current["available_ram_gb"]:.1f} GB available', "Close memory-heavy applications or use a smaller quantized model.")
    elif ram >= 75 or current["available_ram_gb"] < 4:
        add("medium", "RAM", "System RAM headroom is narrowing", "Memory-consuming workloads can compete with local model inference.", f'{ram:.1f}% used · {current["available_ram_gb"]:.1f} GB available', "Check model RAM estimates before loading a local model.")
    if current["gpu_total_vram_gb"] and current["gpu_used_vram_gb"] is not None:
        used = float(current["gpu_used_vram_gb"])
        total = float(current["gpu_total_vram_gb"])
        fraction = used / total if total else 0
        if fraction >= 0.9:
            add("high", "GPU memory", "Dedicated VRAM is nearly full", "Few free GPU memory resources remain for a new local model.", f"{used:.2f} / {total:.2f} GB in use", "Inspect GPU processes or select a smaller model/context.")
        elif fraction >= 0.75:
            add("medium", "GPU memory", "Dedicated VRAM headroom is limited", "Concurrent GPU allocations can prevent a model from fitting.", f"{used:.2f} / {total:.2f} GB in use", "Compare estimated model VRAM with the currently free amount.")
    if disk >= 92 or current["available_storage_gb"] < 10:
        add("high", "Storage", "Free disk space is low", "Model downloads also need temporary-file and runtime headroom.", f'{disk:.1f}% used · {current["available_storage_gb"]:.1f} GB free', "Free disk space before downloading another model.")
    if len(history) >= 2:
        previous_cpu = float(history[-2]["cpu_utilization_percent"])
        delta = cpu - previous_cpu
        direction = "increased" if delta > 1 else "decreased" if delta < -1 else "remained broadly steady"
        severity = "medium" if delta >= 10 else "low"
        add(severity, "CPU trend", f"CPU utilization {direction} since the last sample", "This compares two successive real local hardware readings; it is not a forecast.", f"{previous_cpu:.1f}% → {cpu:.1f}% ({delta:+.1f} percentage points)", "Continue observing the local trend.", "REAL local measurements")

    snapshot = _synthetic_snapshot()
    predicted = _predict(snapshot)
    if predicted >= 80:
        add("medium", "CPU forecast", "Synthetic workload may need more capacity", "The saved Random Forest predicts high next-interval CPU for the generated cloud-workload example.", f'{predicted:.1f}% predicted CPU · {snapshot["incoming_requests"]:,} simulated requests', "Review the rule-based configuration recommendation.", "SIMULATED workload prediction")
    elif predicted < 30:
        add("low", "CPU forecast", "Synthetic workload appears lightly utilized", "The saved model predicts low next-interval CPU for this generated workload sample.", f"{predicted:.1f}% predicted CPU", "Review whether the simulated replica count is larger than needed.", "SIMULATED workload prediction")

    ranked_models = recommend_models(current, context_tokens=8192)
    if ranked_models and ranked_models[0]["fit"] == "Not Recommended":
        add("medium", "Local model fit", "Current memory limits local model choices", "The most compatible curated catalogue entries do not fit the conservative estimate at the selected context.", f'{current["available_ram_gb"]:.1f} GB available RAM · {current.get("gpu_free_vram_gb") or 0:.1f} GB free NVIDIA VRAM', "Try a smaller model or shorter context in the compatibility analyzer.", "REAL hardware + curated model estimates")
    if not observations:
        add("low", "System health", "No immediate capacity warning", "Current host telemetry is below the app's rule-based alert thresholds.", f"CPU {cpu:.1f}% · RAM {ram:.1f}% · disk {disk:.1f}%", "Keep monitoring; thresholds are guidance, not a diagnosis.")
    return {
        "engine": "Transparent rule-based observations · no LLM is integrated",
        "insights": observations,
    }


@app.post("/api/models/recommend")
def model_recommendations(query: ModelQuery) -> Dict[str, Any]:
    hardware_info = query.hardware.model_dump()
    if hardware_info["cpu_threads"] < hardware_info["cpu_cores"]:
        raise HTTPException(status_code=422, detail="Logical CPU threads cannot be fewer than physical cores.")
    if hardware_info["available_ram_gb"] > hardware_info["total_ram_gb"]:
        raise HTTPException(status_code=422, detail="Available RAM cannot exceed total RAM.")
    if hardware_info["available_storage_gb"] > hardware_info["total_storage_gb"]:
        raise HTTPException(status_code=422, detail="Available storage cannot exceed total storage.")
    if hardware_info["gpu_free_vram_gb"] is not None and hardware_info["gpu_total_vram_gb"] is not None:
        if hardware_info["gpu_free_vram_gb"] > hardware_info["gpu_total_vram_gb"]:
            raise HTTPException(status_code=422, detail="Available VRAM cannot exceed total VRAM.")
    results = recommend_models(
        hardware_info,
        context_tokens=query.context_tokens,
        categories=query.categories,
        gpu_friendly_only=query.gpu_friendly_only,
        cpu_friendly_only=query.cpu_friendly_only,
        maximum_parameters_b=query.maximum_parameters_b,
    )
    search = query.search.strip().casefold()
    if search:
        results = [
            item for item in results
            if search in item["name"].casefold()
            or search in item["family"].casefold()
            or search in item["tag"].casefold()
        ]
    if query.sort == "smallest":
        results.sort(key=lambda item: (item["download_gb"], item["fit_rank"]))
    elif query.sort == "largest":
        results.sort(key=lambda item: (-item["download_gb"], item["fit_rank"]))
    elif query.sort != "compatibility":
        raise HTTPException(status_code=422, detail="Sort must be compatibility, smallest, or largest.")
    return {
        "models": results,
        "hardware": hardware_info,
        "upgrade_suggestions": hardware_upgrade_suggestions(hardware_info),
        "catalogue_source": "Maintained local catalogue with official Ollama model-page links",
        "catalogue_size": len(MODEL_CATALOG),
    }


@app.get("/api/ollama")
def ollama_inventory() -> Dict[str, Any]:
    return get_installed_models()


@app.post("/api/cloudwatch")
def cloudwatch(query: CloudWatchQuery) -> Dict[str, Any]:
    try:
        return fetch_cloudwatch_cpu(
            query.region, query.instance_id, query.profile_name
        )
    except (RuntimeError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
