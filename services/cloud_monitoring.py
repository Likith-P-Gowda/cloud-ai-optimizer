"""Opt-in, read-only Amazon CloudWatch EC2 CPU metric query."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict


def fetch_cloudwatch_cpu(
    region: str,
    instance_id: str,
    profile_name: str = "",
) -> Dict[str, Any]:
    """Fetch one recent EC2 CPU datapoint via the AWS credential provider chain."""
    if not region.strip():
        raise ValueError("Enter an AWS region, for example us-east-1.")
    if not instance_id.strip().startswith("i-"):
        raise ValueError("Enter an EC2 instance ID beginning with 'i-'.")
    try:
        import boto3
        from botocore.exceptions import BotoCoreError, ClientError
    except ImportError as error:
        raise RuntimeError(
            "CloudWatch support is optional. Install it with "
            "'python -m pip install boto3'."
        ) from error

    try:
        session_options = {"region_name": region.strip()}
        if profile_name.strip():
            session_options["profile_name"] = profile_name.strip()
        session = boto3.Session(**session_options)
        client = session.client("cloudwatch")
        end_time = datetime.now(timezone.utc)
        response = client.get_metric_statistics(
            Namespace="AWS/EC2",
            MetricName="CPUUtilization",
            Dimensions=[{"Name": "InstanceId", "Value": instance_id.strip()}],
            StartTime=end_time - timedelta(minutes=30),
            EndTime=end_time,
            Period=300,
            Statistics=["Average"],
        )
    except (BotoCoreError, ClientError) as error:
        raise RuntimeError(
            f"CloudWatch read failed ({type(error).__name__}). Check the selected "
            "AWS profile/region, instance, network access, and read-only permissions."
        ) from error

    datapoints = response.get("Datapoints", [])
    if not datapoints:
        raise RuntimeError(
            "CloudWatch returned no CPU datapoints for this instance in the last "
            "30 minutes. Confirm it is publishing metrics and the instance ID is correct."
        )
    latest = max(datapoints, key=lambda point: point["Timestamp"])
    return {
        "source": "REAL AWS CloudWatch (read-only)",
        "instance_id": instance_id.strip(),
        "cpu_utilization_percent": round(float(latest["Average"]), 2),
        "timestamp": latest["Timestamp"],
    }
