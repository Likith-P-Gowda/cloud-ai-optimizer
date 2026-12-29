"""Transparent rule-based sizing recommendations for the demo."""


def recommend_configuration(predicted_cpu: float, ram: float, requests: int,
                            current_config: dict) -> dict:
    """Return recommended capacity and an explanation for each decision."""
    if not 0 <= predicted_cpu <= 100 or not 0 <= ram <= 100:
        raise ValueError("Predicted CPU and RAM utilization must be between 0 and 100.")
    if requests < 0:
        raise ValueError("Incoming requests cannot be negative.")
    for key in ("vcpu", "ram_gb", "replicas"):
        if current_config.get(key, 0) < 1:
            raise ValueError(f"Current configuration {key} must be at least 1.")

    cpu_scale_up = predicted_cpu >= 80
    ram_scale_up = ram >= 85
    horizontal_scale = predicted_cpu >= 80 or (
        predicted_cpu >= 70 and requests >= 5000
    )
    over_provisioned = predicted_cpu < 30 and ram < 45 and requests < 1500

    suggested = dict(current_config)
    reasons = []
    if cpu_scale_up:
        suggested["vcpu"] = max(current_config["vcpu"] + 1,
                                int(current_config["vcpu"] * 1.5 + 0.5))
        reasons.append(
            f"Predicted CPU is {predicted_cpu:.1f}%, above the 80% scale-up threshold."
        )
    else:
        reasons.append(
            f"Predicted CPU is {predicted_cpu:.1f}%, below the 80% CPU scale-up threshold."
        )

    if ram_scale_up:
        suggested["ram_gb"] = max(current_config["ram_gb"] + 4,
                                  int(current_config["ram_gb"] * 1.5 + 0.5))
        reasons.append(f"RAM is {ram:.1f}%, above the 85% upgrade threshold.")
    else:
        reasons.append(f"RAM is {ram:.1f}%, below the 85% upgrade threshold.")

    if horizontal_scale:
        suggested["replicas"] = current_config["replicas"] + 1
        reasons.append(
            "Horizontal scaling is recommended because CPU is at least 80%, "
            "or CPU is at least 70% with 5,000+ incoming requests."
        )
    elif over_provisioned and current_config["replicas"] > 1:
        suggested["replicas"] = current_config["replicas"] - 1
        reasons.append(
            "Low predicted CPU, RAM, and request volume indicate a replica may be "
            "underused; reduce one replica in this simulated recommendation."
        )
    else:
        reasons.append("Current replica count is sufficient for the observed load.")

    if over_provisioned:
        status = "Over-provisioned"
        reasons.append(
            "Predicted CPU <30%, RAM <45%, and fewer than 1,500 requests meet "
            "the demo's under-utilization criteria."
        )
    elif cpu_scale_up or ram_scale_up or horizontal_scale:
        status = "Scale-up recommended"
    else:
        status = "Configuration sufficient"
        reasons.append("Current utilization is within the configured demo thresholds.")

    return {
        "status": status,
        "cpu_increase": cpu_scale_up,
        "ram_upgrade": ram_scale_up,
        "horizontal_scaling": horizontal_scale,
        "over_provisioned": over_provisioned,
        "current": dict(current_config),
        "suggested": suggested,
        "reasons": reasons,
    }
