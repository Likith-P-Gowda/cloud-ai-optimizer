"""Read real local host metrics; NVIDIA telemetry is optional."""

import os
import platform
import shutil
import subprocess
import threading
import time
from typing import Any, Dict, Optional

try:
    import psutil
except ImportError:  # Keep the application able to explain a missing dependency.
    psutil = None


_network_lock = threading.Lock()
_network_sample = None


def _cpu_name() -> str:
    name = platform.processor().strip()
    if platform.system() == "Windows":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                registry_name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            name = registry_name.strip()
        except (ImportError, OSError):
            pass
    return name or platform.machine() or "CPU name unavailable"


def _operating_system() -> str:
    if platform.system() != "Windows":
        return platform.platform()
    try:
        build = int(platform.version().split(".")[-1])
    except ValueError:
        return f"Windows ({platform.version()})"
    release = "11" if build >= 22000 else "10"
    return f"Windows {release} (build {build})"


def _nvidia_metrics() -> Dict[str, Any]:
    empty = {
        "gpu_name": None,
        "gpu_count": 0,
        "gpu_total_vram_gb": None,
        "gpu_free_vram_gb": None,
        "gpu_used_vram_gb": None,
        "gpu_utilization_percent": None,
        "gpu_temperature_c": None,
        "gpu_status": "NVIDIA telemetry unavailable (no supported nvidia-smi device detected).",
    }
    executable = shutil.which("nvidia-smi")
    if not executable:
        return empty
    try:
        result = subprocess.run(
            [
                executable,
                "--query-gpu=name,memory.total,memory.free,memory.used,utilization.gpu,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return empty

    lines = [item.strip() for item in result.stdout.splitlines() if item.strip()]
    if not lines:
        return empty
    columns = [item.strip() for item in lines[0].split(",")]
    if len(columns) != 6:
        return empty
    try:
        total_mb, free_mb, used_mb = (float(columns[index]) for index in (1, 2, 3))
        utilization = float(columns[4])
        temperature = float(columns[5])
    except ValueError:
        return empty

    return {
        "gpu_name": columns[0],
        "gpu_count": len(lines),
        "gpu_total_vram_gb": round(total_mb / 1024, 2),
        "gpu_free_vram_gb": round(free_mb / 1024, 2),
        "gpu_used_vram_gb": round(used_mb / 1024, 2),
        "gpu_utilization_percent": utilization,
        "gpu_temperature_c": temperature,
        "gpu_status": (
            "REAL NVIDIA telemetry via nvidia-smi (first GPU shown)"
            if len(lines) > 1
            else "REAL NVIDIA telemetry via nvidia-smi"
        ),
    }


def _network_rates(
    bytes_sent: int, bytes_received: int
) -> Dict[str, Optional[float]]:
    """Calculate throughput using counter deltas, never fabricated samples."""
    global _network_sample
    now = time.monotonic()
    with _network_lock:
        previous = _network_sample
        _network_sample = (now, bytes_sent, bytes_received)
    if previous is None:
        return {"network_upload_mbps": None, "network_download_mbps": None}
    elapsed = now - previous[0]
    if elapsed <= 0 or bytes_sent < previous[1] or bytes_received < previous[2]:
        return {"network_upload_mbps": None, "network_download_mbps": None}
    return {
        "network_upload_mbps": round((bytes_sent - previous[1]) * 8 / elapsed / 1_000_000, 3),
        "network_download_mbps": round(
            (bytes_received - previous[2]) * 8 / elapsed / 1_000_000, 3
        ),
    }


def detect_hardware() -> Dict[str, Any]:
    """Collect live host and available NVIDIA device information."""
    if psutil is None:
        raise RuntimeError(
            "psutil is not installed. Install project dependencies with "
            "'python -m pip install -r requirements.txt'."
        )

    system_drive = os.environ.get("SystemDrive", os.path.abspath(os.sep))
    disk = psutil.disk_usage(system_drive)
    memory = psutil.virtual_memory()
    network = psutil.net_io_counters()
    gpu = _nvidia_metrics()
    return {
        "source": "REAL local computer",
        "cpu_name": _cpu_name(),
        "cpu_cores": psutil.cpu_count(logical=False) or 1,
        "cpu_threads": psutil.cpu_count(logical=True) or 1,
        "cpu_utilization_percent": round(psutil.cpu_percent(interval=0.1), 1),
        "total_ram_gb": round(memory.total / 1024**3, 2),
        "available_ram_gb": round(memory.available / 1024**3, 2),
        "ram_utilization_percent": round(memory.percent, 1),
        "system_drive": system_drive,
        "total_storage_gb": round(disk.total / 1024**3, 2),
        "available_storage_gb": round(disk.free / 1024**3, 2),
        "disk_utilization_percent": round(disk.percent, 1),
        "network_bytes_sent": int(network.bytes_sent),
        "network_bytes_received": int(network.bytes_recv),
        "operating_system": _operating_system(),
        **_network_rates(network.bytes_sent, network.bytes_recv),
        **gpu,
    }
