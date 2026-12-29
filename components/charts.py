"""Plotly chart builders for monitoring and model analytics."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


CHART_TEMPLATE = "plotly_dark"
CHART_LAYOUT = {
    "template": CHART_TEMPLATE,
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor": "rgba(0,0,0,0)",
    "margin": {"l": 12, "r": 12, "t": 42, "b": 12},
}


def utilization_line(data: pd.DataFrame, column: str, title: str):
    chart = px.line(data, y=column, title=title, markers=True)
    chart.update_traces(line={"color": "#2ea8ff", "width": 2})
    chart.update_layout(**CHART_LAYOUT, yaxis={"range": [0, 100], "ticksuffix": "%"})
    return chart


def utilization_comparison(snapshot: dict):
    data = pd.DataFrame(
        {
            "Resource": ["CPU", "RAM", "Network", "Disk"],
            "Utilization (%)": [
                snapshot["cpu"], snapshot["ram"], snapshot["network"], snapshot["disk"]
            ],
        }
    )
    chart = px.bar(
        data, x="Resource", y="Utilization (%)", color="Resource",
        color_discrete_sequence=["#30a9ff", "#16c6d6", "#688cff", "#53657d"],
        title="Current resource utilization",
    )
    chart.update_layout(**CHART_LAYOUT, showlegend=False, yaxis={"range": [0, 100]})
    return chart


def network_throughput(data: pd.DataFrame):
    chart = go.Figure()
    chart.add_trace(go.Scatter(
        x=data["time"], y=data["Upload Mbps"], mode="lines+markers",
        name="Upload", line={"color": "#2ea8ff"},
    ))
    chart.add_trace(go.Scatter(
        x=data["time"], y=data["Download Mbps"], mode="lines+markers",
        name="Download", line={"color": "#16c6d6"},
    ))
    chart.update_layout(
        title="REAL network throughput",
        xaxis_title="Local sample time",
        yaxis_title="Mbps",
        **CHART_LAYOUT,
        yaxis={"rangemode": "tozero"},
    )
    return chart


def actual_vs_predicted(data: pd.DataFrame, predictions):
    chart = go.Figure()
    chart.add_trace(go.Scatter(
        y=data["future_cpu"], mode="lines", name="Synthetic actual CPU",
        line={"color": "#16c6d6"},
    ))
    chart.add_trace(go.Scatter(
        y=predictions, mode="lines", name="Model-predicted CPU",
        line={"color": "#ffb454", "dash": "dot"},
    ))
    chart.update_layout(
        title="Actual vs predicted next-interval CPU",
        xaxis_title="Synthetic test sample",
        yaxis_title="CPU utilization (%)",
        **CHART_LAYOUT,
        yaxis={"range": [0, 100], "ticksuffix": "%"},
    )
    return chart
