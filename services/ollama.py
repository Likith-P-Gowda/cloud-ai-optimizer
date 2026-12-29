"""Read installed models from the local Ollama HTTP API only."""

import json
from typing import Any, Dict
from urllib.error import URLError
from urllib.request import urlopen


def get_installed_models(timeout: float = 1.5) -> Dict[str, Any]:
    """Query localhost Ollama tags; never contacts a remote Ollama host."""
    try:
        with urlopen("http://127.0.0.1:11434/api/tags", timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, URLError, TimeoutError):
        return {
            "available": False,
            "models": [],
            "message": "Ollama local API is unavailable at 127.0.0.1:11434.",
        }
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {
            "available": False,
            "models": [],
            "message": "Ollama local API returned an unreadable model list.",
        }

    if not isinstance(payload, dict):
        return {
            "available": False,
            "models": [],
            "message": "Ollama API returned an invalid response shape.",
        }
    models = payload.get("models")
    if not isinstance(models, list):
        return {
            "available": False,
            "models": [],
            "message": "Ollama API response did not contain a valid model list.",
        }
    installed = []
    for item in models:
        if not isinstance(item, dict):
            continue
        try:
            size_gb = round(float(item.get("size", 0) or 0) / 1024**3, 2)
        except (TypeError, ValueError):
            return {
                "available": False,
                "models": [],
                "message": "Ollama API returned an invalid model size.",
            }
        installed.append(
            {
                "name": str(item.get("name") or "Unknown model"),
                "size_gb": size_gb,
                "modified_at": str(item.get("modified_at") or ""),
            }
        )
    return {
        "available": True,
        "models": installed,
        "message": "Connected to the local Ollama API.",
    }
