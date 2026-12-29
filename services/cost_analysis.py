"""Illustrative monthly cost and utilization efficiency estimates."""


def estimate_cost(current: dict, recommended: dict, snapshot: dict) -> dict:
    """Estimate simulated monthly cost using transparent fixed demo rates."""
    def monthly(configuration):
        return round(
            configuration["replicas"]
            * (configuration["vcpu"] * 18.0 + configuration["ram_gb"] * 5.0),
            2,
        )

    current_cost = monthly(current)
    recommended_cost = monthly(recommended)
    mean_utilization = (
        snapshot["cpu"] + snapshot["ram"] + snapshot["network"] + snapshot["disk"]
    ) / 4
    efficiency = round(max(0.0, min(100.0, 100.0 - abs(65.0 - mean_utilization))), 1)
    return {
        "current_monthly": current_cost,
        "recommended_monthly": recommended_cost,
        "potential_savings": round(max(0.0, current_cost - recommended_cost), 2),
        "efficiency": efficiency,
        "rates": "$18/vCPU-month + $5/GB RAM-month per replica (illustrative)",
    }
