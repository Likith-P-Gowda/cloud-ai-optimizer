"""Conservative local-LLM compatibility estimates using a curated model catalogue."""

from typing import Any, Dict, List, Optional, Sequence


# Download sizes, parameter labels, quantizations, and advertised context limits are
# curated from the linked official Ollama library pages; they are not live registry data.
MODEL_CATALOG: List[Dict[str, Any]] = [
    {
        "name": "Qwen 2.5 0.5B Instruct",
        "family": "Qwen",
        "tag": "qwen2.5:0.5b-instruct-q4_K_M",
        "parameters_b": 0.494,
        "quantization": "Q4_K_M",
        "download_gb": 0.398,
        "native_context": 32768,
        "categories": ["Chat", "Mathematics", "Small language models"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/qwen2.5:0.5b-instruct-q4_K_M",
    },
    {
        "name": "Qwen 2.5 3B Instruct",
        "family": "Qwen",
        "tag": "qwen2.5:3b-instruct-q4_K_M",
        "parameters_b": 3.09,
        "quantization": "Q4_K_M",
        "download_gb": 1.9,
        "native_context": 32768,
        "categories": ["Chat", "Mathematics", "Small language models"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/qwen2.5:3b-instruct-q4_K_M",
    },
    {
        "name": "Qwen 2.5 7B Instruct",
        "family": "Qwen",
        "tag": "qwen2.5:7b-instruct-q4_K_M",
        "parameters_b": 7.62,
        "quantization": "Q4_K_M",
        "download_gb": 4.7,
        "native_context": 32768,
        "categories": ["Chat", "Mathematics"],
        "cpu_friendly": False,
        "url": "https://ollama.com/library/qwen2.5:7b-instruct-q4_K_M",
    },
    {
        "name": "Qwen 2.5 Coder 1.5B",
        "family": "Qwen",
        "tag": "qwen2.5-coder:1.5b",
        "parameters_b": 1.5,
        "quantization": "Ollama default tag (quantization label not listed)",
        "download_gb": 0.986,
        "native_context": 32768,
        "categories": ["Coding", "Small language models"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/qwen2.5-coder/tags",
    },
    {
        "name": "Qwen 2.5 Coder 3B Instruct",
        "family": "Qwen",
        "tag": "qwen2.5-coder:3b-instruct-q4_K_M",
        "parameters_b": 3.09,
        "quantization": "Q4_K_M",
        "download_gb": 1.9,
        "native_context": 32768,
        "categories": ["Coding", "Small language models"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/qwen2.5-coder:3b-instruct-q4_K_M",
    },
    {
        "name": "Qwen 2.5 Coder 7B",
        "family": "Qwen",
        "tag": "qwen2.5-coder:7b-instruct-q4_K_M",
        "parameters_b": 7.62,
        "quantization": "Q4_K_M",
        "download_gb": 4.7,
        "native_context": 32768,
        "categories": ["Coding"],
        "cpu_friendly": False,
        "url": "https://ollama.com/library/qwen2.5-coder:7b-instruct-q4_K_M",
    },
    {
        "name": "Llama 3.2 1B Instruct",
        "family": "Llama",
        "tag": "llama3.2:1b-instruct-q4_K_M",
        "parameters_b": 1.24,
        "quantization": "Q4_K_M",
        "download_gb": 0.808,
        "native_context": 32768,
        "categories": ["Chat", "Small language models"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/llama3.2:1b-instruct-q4_K_M",
    },
    {
        "name": "Llama 3.2 3B Instruct",
        "family": "Llama",
        "tag": "llama3.2:3b",
        "parameters_b": 3.0,
        "quantization": "Ollama default tag (quantization label not listed)",
        "download_gb": 2.0,
        "native_context": 32768,
        "categories": ["Chat", "Small language models"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/llama3.2/tags",
    },
    {
        "name": "Gemma 3 1B IT",
        "family": "Gemma",
        "tag": "gemma3:1b-it-q4_K_M",
        "parameters_b": 1.0,
        "quantization": "Q4_K_M",
        "download_gb": 0.806,
        "native_context": 32768,
        "categories": ["Chat", "Small language models"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/gemma3:1b-it-q4_K_M",
    },
    {
        "name": "Gemma 3 4B IT",
        "family": "Gemma",
        "tag": "gemma3:4b-it-q4_K_M",
        "parameters_b": 4.0,
        "quantization": "Q4_K_M",
        "download_gb": 3.4,
        "native_context": 32768,
        "categories": ["Chat"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/gemma3/tags",
    },
    {
        "name": "Phi 3.5 Mini Instruct",
        "family": "Phi",
        "tag": "phi3.5:3.8b-mini-instruct-q4_K_M",
        "parameters_b": 3.82,
        "quantization": "Q4_K_M",
        "download_gb": 2.4,
        "native_context": 4096,
        "categories": ["Chat", "Reasoning", "Small language models"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/phi3.5:3.8b-mini-instruct-q4_K_M",
    },
    {
        "name": "DeepSeek R1 Distill Qwen 1.5B",
        "family": "DeepSeek",
        "tag": "deepseek-r1:1.5b-qwen-distill-q4_K_M",
        "parameters_b": 1.78,
        "quantization": "Q4_K_M",
        "download_gb": 1.1,
        "native_context": 32768,
        "categories": ["Reasoning", "Mathematics", "Small language models"],
        "cpu_friendly": True,
        "url": "https://ollama.com/library/deepseek-r1:1.5b-qwen-distill-q4_K_M",
    },
    {
        "name": "DeepSeek R1 Distill Qwen 7B",
        "family": "DeepSeek",
        "tag": "deepseek-r1:7b",
        "parameters_b": 7.0,
        "quantization": "Ollama default tag (quantization label not listed)",
        "download_gb": 4.7,
        "native_context": 32768,
        "categories": ["Reasoning", "Mathematics"],
        "cpu_friendly": False,
        "url": "https://ollama.com/library/deepseek-r1/tags",
    },
    {
        "name": "Mistral 7B Instruct",
        "family": "Mistral",
        "tag": "mistral:7b-instruct-q4_K_M",
        "parameters_b": 7.24,
        "quantization": "Q4_K_M",
        "download_gb": 4.4,
        "native_context": 32768,
        "categories": ["Chat", "Coding"],
        "cpu_friendly": False,
        "url": "https://ollama.com/library/mistral:7b-instruct-q4_K_M",
    },
]

CONTEXT_CHOICES = (2048, 4096, 8192, 16384, 32768)
FIT_RANK = {
    "Excellent Fit": 0,
    "Good Fit": 1,
    "Possible with CPU Offloading": 2,
    "Not Recommended": 3,
}


def _number(profile: Dict[str, Any], key: str) -> float:
    try:
        value = float(profile.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, value)


def estimate_requirements(model: Dict[str, Any], context_tokens: int) -> Dict[str, float]:
    """Estimate quantized weights, KV cache, runtime overhead, and disk headroom."""
    weights = float(model["download_gb"])
    kv_cache = float(model["parameters_b"]) * context_tokens / 1000 * 0.008
    gpu_runtime = max(0.8, weights * 0.12)
    cpu_runtime = max(1.25, weights * 0.18)
    return {
        "weight_memory_gb": round(weights * 1.12, 2),
        "kv_cache_gb": round(kv_cache, 2),
        "gpu_runtime_gb": round(gpu_runtime, 2),
        "cpu_runtime_gb": round(cpu_runtime, 2),
        "vram_gb": round(weights * 1.12 + kv_cache + gpu_runtime, 2),
        "ram_gb": round(weights * 1.18 + kv_cache + cpu_runtime, 2),
        "download_gb": weights,
        "storage_required_gb": round(max(1.0, weights * 1.25), 2),
    }


def analyze_compatibility(
    model: Dict[str, Any],
    hardware: Dict[str, Any],
    context_tokens: int = 8192,
) -> Dict[str, Any]:
    """Classify a model using available memory, storage, and a CPU capability floor."""
    context = min(int(context_tokens), int(model["native_context"]))
    if context < 1:
        raise ValueError("Context length must be a positive number of tokens.")
    estimate = estimate_requirements(model, context)
    available_ram = _number(hardware, "available_ram_gb")
    available_disk = _number(hardware, "available_storage_gb")
    available_vram = _number(hardware, "gpu_free_vram_gb")
    cpu_cores = int(_number(hardware, "cpu_cores"))
    gpu_name = str(hardware.get("gpu_name") or "").strip()
    has_gpu = bool(gpu_name) and available_vram > 0
    disk_fits = available_disk >= estimate["storage_required_gb"]
    gpu_fits = has_gpu and estimate["vram_gb"] <= available_vram * 0.9
    host_ram_fits = estimate["ram_gb"] <= available_ram * 0.75
    gpu_partial = has_gpu and available_vram >= min(1.0, estimate["vram_gb"] * 0.25)
    cpu_fits = host_ram_fits and cpu_cores >= 2

    if not disk_fits or cpu_cores < 2:
        fit = "Not Recommended"
        explanation = (
            "The local disk lacks safe download/install headroom."
            if not disk_fits
            else "The detected CPU core count is below the minimum used by this estimator."
        )
    elif gpu_fits and host_ram_fits and cpu_cores >= 4:
        if estimate["vram_gb"] <= available_vram * 0.72:
            fit = "Excellent Fit"
            explanation = (
                "Estimated model weights, context KV cache, runtime reserve, host RAM, "
                "and download headroom all fit with extra free-VRAM margin."
            )
        else:
            fit = "Good Fit"
            explanation = (
                "The full estimated GPU footprint fits within currently free VRAM "
                "while leaving a conservative margin."
            )
    elif gpu_fits and host_ram_fits:
        fit = "Good Fit"
        explanation = (
            "The estimated GPU footprint fits; the host meets the basic RAM requirement."
        )
    elif cpu_fits and has_gpu and gpu_partial:
        fit = "Possible with CPU Offloading"
        explanation = (
            "Current free VRAM cannot safely hold the full estimated footprint, but "
            "available host RAM and some usable GPU memory allow a split/offloaded run."
        )
    elif cpu_fits:
        fit = "Good Fit"
        explanation = (
            "The estimated model, context, and runtime fit within the reserved host-RAM "
            "budget for CPU inference. Expect lower throughput than a suitable GPU run."
        )
    else:
        fit = "Not Recommended"
        explanation = (
            "After reserving memory for the OS, other applications, KV cache, and "
            "runtime, available RAM/VRAM is insufficient for a conservative estimate."
        )

    if available_disk < estimate["storage_required_gb"] and fit != "Not Recommended":
        fit = "Not Recommended"
        explanation = "Available storage is below the model download plus temporary-file reserve."

    gpu_mode = (
        "Model weights fit in GPU VRAM; host RAM is still required."
        if gpu_fits
        else "CPU offloading is likely; this analyzer does not benchmark it."
        if has_gpu and gpu_partial
        else "CPU-only inference fits host RAM; free GPU VRAM is insufficient."
        if has_gpu
        else "CPU inference; no NVIDIA GPU was detected or reported."
    )
    if has_gpu:
        gpu_capacity = available_vram
        host_context_limit = available_ram
    else:
        gpu_capacity = 0.0
        host_context_limit = available_ram
    maximum_context = min(int(model["native_context"]), context, 32768)
    recommended_context = 0
    for candidate in CONTEXT_CHOICES:
        if candidate > maximum_context:
            continue
        candidate_estimate = estimate_requirements(model, candidate)
        fits_gpu = has_gpu and candidate_estimate["vram_gb"] <= gpu_capacity * 0.9
        fits_cpu = candidate_estimate["ram_gb"] <= host_context_limit * 0.75
        if (fits_gpu and candidate_estimate["ram_gb"] <= available_ram * 0.75) or (
            not fits_gpu and fits_cpu
        ):
            recommended_context = candidate

    return {
        **model,
        **estimate,
        "fit": fit,
        "fit_rank": FIT_RANK[fit],
        "explanation": explanation,
        "gpu_mode": gpu_mode,
        "gpu_fit": bool(gpu_fits),
        "cpu_friendly": bool(model["cpu_friendly"]),
        "gpu_friendly": bool(has_gpu and estimate["vram_gb"] <= available_vram),
        "context_tokens": context,
        "recommended_context": recommended_context,
        "performance_category": (
            "Not suitable within the estimated memory budget"
            if fit == "Not Recommended"
            else "Comfortable GPU residency (heuristic)"
            if fit == "Excellent Fit"
            else "GPU fit with tighter headroom (heuristic)"
            if fit == "Good Fit" and gpu_fits
            else "CPU / offload; throughput may be constrained (heuristic)"
        ),
        "disk_fits": disk_fits,
    }


def recommend_models(
    hardware: Dict[str, Any],
    context_tokens: int = 8192,
    categories: Optional[Sequence[str]] = None,
    gpu_friendly_only: bool = False,
    cpu_friendly_only: bool = False,
    maximum_parameters_b: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """Return compatibility-ranked curated model recommendations."""
    selected_categories = set(categories or [])
    recommendations = []
    for model in MODEL_CATALOG:
        if selected_categories and not selected_categories.intersection(model["categories"]):
            continue
        if maximum_parameters_b is not None and model["parameters_b"] > maximum_parameters_b:
            continue
        result = analyze_compatibility(model, hardware, context_tokens)
        if gpu_friendly_only and not result["gpu_friendly"]:
            continue
        if cpu_friendly_only and not result["cpu_friendly"]:
            continue
        recommendations.append(result)
    return sorted(
        recommendations,
        key=lambda item: (
            item["fit_rank"],
            item["download_gb"],
            item["parameters_b"],
        ),
    )


def hardware_upgrade_suggestions(hardware: Dict[str, Any]) -> List[str]:
    """Explain potential bottlenecks from available hardware evidence."""
    suggestions = []
    ram = _number(hardware, "available_ram_gb")
    total_ram = _number(hardware, "total_ram_gb")
    vram = _number(hardware, "gpu_free_vram_gb")
    disk = _number(hardware, "available_storage_gb")
    cpu_cores = int(_number(hardware, "cpu_cores"))
    if total_ram < 16 or ram < 6:
        suggestions.append(
            "System RAM is a likely constraint: consider more memory capacity; "
            "this is a capacity observation, not a performance guarantee."
        )
    else:
        suggestions.append(
            f"Available system RAM is {ram:.1f} GB of {total_ram:.1f} GB total; "
            "larger contexts and CPU offloading consume additional host memory."
        )
    if vram <= 0:
        suggestions.append(
            "No NVIDIA VRAM telemetry is available. If local GPU inference matters, "
            "an accelerator with more usable VRAM can broaden model choices; the app "
            "does not assume a GPU exists."
        )
    elif vram < 8:
        suggestions.append(
            f"Only {vram:.1f} GB GPU memory is currently free. VRAM is the main "
            "constraint for larger models/context; close GPU workloads or consider "
            "a higher-VRAM accelerator."
        )
    if cpu_cores < 6:
        suggestions.append(
            "The detected CPU has limited physical cores for offloaded inference; "
            "favor smaller quantized models or evaluate a higher-core CPU."
        )
    if disk < 15:
        suggestions.append(
            f"Only {disk:.1f} GB storage is free; retain extra space for downloads, "
            "temporary files, and model variants before installing models."
        )
    else:
        suggestions.append(
            f"Available storage is {disk:.1f} GB; allow room beyond each model's "
            "listed download size for temporary files and additional variants."
        )
    return suggestions
