"""CloudPulse AI: local hardware monitoring and ML optimization dashboard."""

import pandas as pd
import streamlit as st

from components.charts import (
    actual_vs_predicted,
    network_throughput,
    utilization_comparison,
    utilization_line,
)
from components.metrics import metric_row
from config import CURRENT_CONFIGURATION, DATASET_PATH
from services.cost_analysis import estimate_cost
from services.cloud_monitoring import fetch_cloudwatch_cpu
from services.hardware_monitor import detect_hardware
from services.model_compatibility import (
    CONTEXT_CHOICES,
    hardware_upgrade_suggestions,
    recommend_models,
)
from services.monitoring import get_snapshot
from services.ollama import get_installed_models
from services.optimization import recommend_configuration
from services.prediction import load_model, predict_cpu, predict_many

st.set_page_config(
    page_title="CloudPulse AI | Resource Optimization",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #07111f; color: #e8f0fa; }
    [data-testid="stSidebar"] { background: #0b1727; border-right: 1px solid #1b2c42; }
    [data-testid="stMetric"] {
      background: linear-gradient(145deg, #10243a, #0d1b2b);
      border: 1px solid #203952; padding: 16px 18px; border-radius: 12px;
    }
    [data-testid="stMetricLabel"] { color: #9eb4ca; }
    h1, h2, h3 { color: #f0f6ff; }
    .eyebrow { color: #54c9e8; font-size: .82rem; letter-spacing: .12em;
      text-transform: uppercase; font-weight: 700; }
    .info-note { color: #9eb4ca; font-size: .9rem; }
    div[data-testid="stAlert"] { border-radius: 10px; }
    </style>
    """,
    unsafe_allow_html=True,
)

PAGES = [
    "Overview",
    "Live Monitoring",
    "AI Predictions",
    "Configuration Optimizer",
    "Cost Analytics",
    "Model Performance",
    "AI Model Compatibility Analyzer",
    "About",
]


@st.cache_data(show_spinner=False)
def get_dataset():
    return pd.read_csv(DATASET_PATH)


def get_context():
    history = get_dataset()
    if "monitor_seed" not in st.session_state:
        st.session_state.monitor_seed = 7
    if "history_window" not in st.session_state:
        st.session_state.history_window = history.tail(48).reset_index(drop=True)
    return history, get_snapshot(history, st.session_state.monitor_seed)


def latest_prediction(snapshot):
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


def show_recommendations(result):
    st.subheader("Why these recommendations?")
    for reason in result["reasons"]:
        st.write(f"- {reason}")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Existing configuration")
        st.dataframe(pd.DataFrame([result["current"]]), width="stretch", hide_index=True)
    with right:
        st.markdown("#### Suggested configuration")
        st.dataframe(pd.DataFrame([result["suggested"]]), width="stretch", hide_index=True)
    st.caption(
        "Recommendations are simulated guidance only. Nothing is applied to an AWS, "
        "Azure, or other cloud account."
    )


def show_prediction_summary(snapshot, predicted):
    result = recommend_configuration(
        predicted, snapshot["ram"], snapshot["incoming_requests"], CURRENT_CONFIGURATION
    )
    if predicted >= 85:
        performance, risk = "High overload risk", "High"
    elif predicted >= 70 or snapshot["ram"] >= 85:
        performance, risk = "Elevated load", "Medium"
    else:
        performance, risk = "Within operating range", "Low"
    metric_row(
        [
            ("Predicted next CPU", f"{predicted:.1f}%", "next synthetic interval"),
            ("Performance status", performance, "based on prediction and thresholds"),
            ("Risk level", risk, "demo classification"),
        ]
    )
    st.subheader("Configuration recommendations")
    show_recommendations(result)
    costs = estimate_cost(CURRENT_CONFIGURATION, result["suggested"], snapshot)
    st.subheader("Estimated resource requirements")
    metric_row(
        [
            ("Suggested vCPU", str(result["suggested"]["vcpu"]), "per simulated replica"),
            ("Suggested RAM", f'{result["suggested"]["ram_gb"]} GB', "per simulated replica"),
            ("Suggested replicas", str(result["suggested"]["replicas"]), "horizontal capacity"),
        ]
    )
    st.caption(
        f"Simulated recommended monthly cost: ${costs['recommended_monthly']:,.2f} "
        f"(illustrative estimate, not cloud billing data)."
    )


def render_live_hardware_metrics():
    try:
        current = detect_hardware()
    except (RuntimeError, OSError) as error:
        st.error(f"Could not collect local hardware metrics: {error}")
        return

    st.caption(
        "**REAL · Local computer metrics** · sampled from psutil and nvidia-smi where "
        "available. These are not cloud-provider metrics."
    )
    gpu_name = current["gpu_name"] or "NVIDIA telemetry unavailable"
    vram = (
        f'{current["gpu_used_vram_gb"]:.1f} / '
        f'{current["gpu_total_vram_gb"]:.1f} GB'
        if current["gpu_total_vram_gb"] is not None
        else "N/A"
    )
    metric_row(
        [
            ("CPU utilization", f'{current["cpu_utilization_percent"]:.1f}%', "REAL · local"),
            (
                "RAM utilization",
                f'{current["ram_utilization_percent"]:.1f}%',
                f'{current["available_ram_gb"]:.1f} GB available of {current["total_ram_gb"]:.1f} GB',
            ),
            (
                "Disk utilization",
                f'{current["disk_utilization_percent"]:.1f}%',
                f'{current["available_storage_gb"]:.1f} GB free',
            ),
            ("GPU utilization", (
                f'{current["gpu_utilization_percent"]:.0f}%'
                if current["gpu_utilization_percent"] is not None else "N/A"
            ), gpu_name),
        ]
    )
    metric_row(
        [
            ("GPU VRAM used", vram, current["gpu_status"]),
            (
                "GPU temperature",
                f'{current["gpu_temperature_c"]:.0f} °C'
                if current["gpu_temperature_c"] is not None else "N/A",
                "nvidia-smi" if current["gpu_temperature_c"] is not None else "not reported",
            ),
            (
                "Network upload",
                f'{current["network_upload_mbps"]:.3f} Mbps'
                if current["network_upload_mbps"] is not None else "Sampling…",
                f'{current["network_bytes_sent"] / 1024**2:.1f} MB sent total',
            ),
            (
                "Network download",
                f'{current["network_download_mbps"]:.3f} Mbps'
                if current["network_download_mbps"] is not None else "Sampling…",
                f'{current["network_bytes_received"] / 1024**2:.1f} MB received total',
            ),
        ]
    )

    if "real_hardware_history" not in st.session_state:
        st.session_state.real_hardware_history = []
    st.session_state.real_hardware_history.append(
        {
            "time": pd.Timestamp.now(),
            "CPU": current["cpu_utilization_percent"],
            "RAM": current["ram_utilization_percent"],
            "Disk": current["disk_utilization_percent"],
            "GPU": current["gpu_utilization_percent"],
            "Upload Mbps": current["network_upload_mbps"],
            "Download Mbps": current["network_download_mbps"],
        }
    )
    st.session_state.real_hardware_history = st.session_state.real_hardware_history[-120:]
    history = pd.DataFrame(st.session_state.real_hardware_history)
    if not history.empty:
        charts = st.columns(2)
        for column, title in (("CPU", "CPU"), ("RAM", "RAM"), ("Disk", "Disk"), ("GPU", "GPU")):
            chart_column = charts[0] if column in ("CPU", "Disk") else charts[1]
            series = history.dropna(subset=[column])
            if not series.empty:
                figure = utilization_line(series.set_index("time"), column, f"REAL {title} history")
                chart_column.plotly_chart(figure, width="stretch")
        throughput = history.dropna(subset=["Upload Mbps", "Download Mbps"], how="all")
        if not throughput.empty:
            st.plotly_chart(network_throughput(throughput), width="stretch")
        st.caption("Chart history is held in this Streamlit session and updates every 3 seconds.")

    with st.expander("Detected CPU, operating system, and storage details"):
        detail_columns = st.columns(3)
        detail_columns[0].markdown(
            f"**CPU:** {current['cpu_name']}  \n"
            f"**Physical cores:** {current['cpu_cores']}  \n"
            f"**Logical threads:** {current['cpu_threads']}"
        )
        detail_columns[1].markdown(
            f"**Operating system:** {current['operating_system']}  \n"
            f"**System drive:** {current['system_drive']}  \n"
            f"**Total drive capacity:** {current['total_storage_gb']:.1f} GB"
        )
        detail_columns[2].markdown(
            f"**GPU:** {gpu_name}  \n"
            f"**Dedicated VRAM free:** "
            f"{current['gpu_free_vram_gb'] if current['gpu_free_vram_gb'] is not None else 'N/A'} GB"
        )


@st.fragment(run_every="3s")
def live_hardware_panel():
    render_live_hardware_metrics()


def render_cloudwatch():
    st.subheader("Optional AWS CloudWatch · read-only")
    enabled = st.checkbox(
        "Configure an AWS CloudWatch EC2 CPU query",
        key="cloudwatch_enabled",
    )
    if not enabled:
        st.info("No real cloud connection configured. Displaying local hardware metrics.")
        return

    st.caption(
        "Uses your local AWS SDK credential chain/profile for a read-only "
        "AWS/EC2 CPUUtilization query. No access keys are entered or displayed here."
    )
    with st.form("cloudwatch_query"):
        region = st.text_input("AWS region", value="us-east-1")
        profile = st.text_input(
            "AWS shared credentials profile (optional)",
            value="",
            placeholder="default",
            help="Leave blank to use the standard AWS credential provider chain.",
        )
        instance_id = st.text_input("EC2 instance ID", placeholder="i-0123456789abcdef0")
        query = st.form_submit_button("Query CloudWatch CPU (read-only)", type="primary")
    if query:
        try:
            st.session_state.cloudwatch_result = fetch_cloudwatch_cpu(
                region, instance_id, profile
            )
        except (RuntimeError, ValueError) as error:
            st.session_state.cloudwatch_result = None
            st.error(str(error))
    result = st.session_state.get("cloudwatch_result")
    if result:
        st.success(f'{result["source"]} · {result["instance_id"]}')
        st.metric("EC2 CPU utilization", f'{result["cpu_utilization_percent"]:.2f}%', "AWS CloudWatch")
        st.caption(f'Datapoint timestamp: {result["timestamp"]}')


def _manual_hardware_form(default_profile):
    with st.expander("Manual hardware configuration", expanded=default_profile is None):
        st.caption("Manual entries are user-provided estimates, not automatically detected readings.")
        with st.form("manual_hardware"):
            first, second, third, fourth = st.columns(4)
            cpu_name = first.text_input(
                "CPU name",
                value=(default_profile or {}).get("cpu_name", "Manual CPU configuration"),
            )
            cpu_cores = second.number_input(
                "Physical CPU cores", 1, 256,
                int((default_profile or {}).get("cpu_cores", 8)),
            )
            cpu_threads = third.number_input(
                "Logical CPU threads", 1, 512,
                int((default_profile or {}).get("cpu_threads", 16)),
            )
            operating_system = fourth.text_input(
                "Operating system",
                value=(default_profile or {}).get("operating_system", "Not specified"),
            )
            ram_total, ram_free, storage_free = st.columns(3)
            total_ram = ram_total.number_input(
                "Total system RAM (GB)", 1.0, 2048.0,
                float((default_profile or {}).get("total_ram_gb", 16.0)), 1.0,
            )
            available_ram = ram_free.number_input(
                "Available system RAM (GB)", 0.1, 2048.0,
                float((default_profile or {}).get("available_ram_gb", 8.0)), 0.5,
            )
            available_storage = storage_free.number_input(
                "Available disk storage (GB)", 0.0, 100000.0,
                float((default_profile or {}).get("available_storage_gb", 100.0)), 5.0,
            )
            use_gpu = st.checkbox(
                "I have an accelerator and know its available VRAM",
                value=bool((default_profile or {}).get("gpu_name")),
            )
            gpu_name, gpu_total, gpu_vram, total_storage = st.columns(4)
            name = gpu_name.text_input(
                "GPU/accelerator name",
                value=(default_profile or {}).get("gpu_name") or "",
                disabled=not use_gpu,
            )
            total_vram = gpu_total.number_input(
                "Total dedicated VRAM (GB)", 0.0, 2048.0,
                float((default_profile or {}).get("gpu_total_vram_gb") or 0.0),
                0.5, disabled=not use_gpu,
            )
            free_vram = gpu_vram.number_input(
                "Available dedicated VRAM (GB)", 0.0, 2048.0,
                float((default_profile or {}).get("gpu_free_vram_gb") or 0.0),
                0.5, disabled=not use_gpu,
            )
            storage_total = total_storage.number_input(
                "Total system-drive capacity (GB)", 1.0, 100000.0,
                float((default_profile or {}).get("total_storage_gb", 500.0)), 10.0,
            )
            submitted = st.form_submit_button("Use these hardware specifications")
        if submitted:
            if available_ram > total_ram:
                st.error("Available RAM cannot be greater than total RAM.")
            elif cpu_threads < cpu_cores:
                st.error("Logical CPU threads cannot be fewer than physical CPU cores.")
            elif available_storage > storage_total:
                st.error("Available disk storage cannot be greater than total capacity.")
            elif use_gpu and free_vram > total_vram:
                st.error("Available VRAM cannot be greater than total dedicated VRAM.")
            else:
                st.session_state.compatibility_hardware = {
                    "source": "MANUAL user-provided hardware profile",
                    "cpu_name": cpu_name or "Manual CPU configuration",
                    "cpu_cores": int(cpu_cores),
                    "cpu_threads": int(cpu_threads),
                    "total_ram_gb": float(total_ram),
                    "available_ram_gb": float(available_ram),
                    "available_storage_gb": float(available_storage),
                    "total_storage_gb": float(storage_total),
                    "gpu_name": name if use_gpu and name.strip() else None,
                    "gpu_total_vram_gb": float(total_vram) if use_gpu else None,
                    "gpu_free_vram_gb": float(free_vram) if use_gpu else None,
                    "operating_system": operating_system or "Manually configured",
                }
                st.success("Manual hardware profile saved for this session.")


def render_model_compatibility():
    st.title("AI Model Compatibility Analyzer")
    st.caption(
        "Estimate which curated local models may fit your available hardware. "
        "Compatibility is a conservative memory heuristic, not a performance benchmark."
    )
    if st.button("Auto Detect Hardware", type="primary"):
        try:
            st.session_state.compatibility_hardware = detect_hardware()
            st.success("Hardware detected from this computer.")
        except (RuntimeError, OSError) as error:
            st.error(f"Automatic hardware detection failed: {error}")

    hardware = st.session_state.get("compatibility_hardware")
    _manual_hardware_form(hardware)
    hardware = st.session_state.get("compatibility_hardware")
    if not hardware:
        st.info("Select **Auto Detect Hardware** or enter a manual hardware profile to continue.")
        return
    st.caption(f"Hardware profile source: **{hardware['source']}**")
    gpu_label = hardware.get("gpu_name") or "No NVIDIA GPU telemetry"
    gpu_total = hardware.get("gpu_total_vram_gb")
    gpu_used = hardware.get("gpu_used_vram_gb")
    gpu_details = (
        f'{gpu_label} · {gpu_used:.1f} GB used of {gpu_total:.1f} GB total'
        if gpu_total is not None and gpu_used is not None
        else gpu_label
    )
    metric_row(
        [
            ("CPU", hardware.get("cpu_name", "Not provided"), f'{hardware["cpu_cores"]} cores · {hardware["cpu_threads"]} threads'),
            ("Available system RAM", f'{hardware["available_ram_gb"]:.1f} GB', f'{hardware["total_ram_gb"]:.1f} GB total'),
            ("Available GPU VRAM", (
                f'{hardware["gpu_free_vram_gb"]:.1f} GB'
                if hardware.get("gpu_free_vram_gb") is not None else "N/A"
            ), gpu_details),
            ("Available storage", f'{hardware["available_storage_gb"]:.1f} GB', "system drive"),
        ]
    )
    st.markdown("#### Hardware upgrade considerations")
    for suggestion in hardware_upgrade_suggestions(hardware):
        st.write(f"- {suggestion}")
    with st.expander("Detected OS and accelerator telemetry"):
        st.markdown(
            f'**Operating system:** {hardware.get("operating_system", "Not provided")}  \n'
            f'**Total system-drive capacity:** {hardware.get("total_storage_gb", 0):.1f} GB  \n'
            f'**GPU utilization:** {hardware.get("gpu_utilization_percent", "N/A")}  \n'
            f'**GPU temperature:** {hardware.get("gpu_temperature_c", "N/A")} °C  \n'
            f'**Dedicated VRAM used / total:** '
            f'{gpu_used if gpu_used is not None else "N/A"} / '
            f'{gpu_total if gpu_total is not None else "N/A"} GB'
        )

    st.markdown("#### Model search and filters")
    left, middle, right = st.columns(3)
    categories = left.multiselect(
        "Capabilities",
        ["Chat", "Coding", "Reasoning", "Mathematics", "Small language models"],
        help="Leave empty to include all capabilities.",
    )
    maximum_parameters = middle.select_slider(
        "Largest parameter class to include (B)",
        options=[0.5, 1.5, 3.0, 4.0, 7.0, 8.0],
        value=8.0,
    )
    context_tokens = right.select_slider(
        "Evaluate context length",
        options=CONTEXT_CHOICES,
        value=8192,
        format_func=lambda value: f"{value:,} tokens",
    )
    gpu_only, cpu_only, sort_column = st.columns(3)
    gpu_friendly_only = gpu_only.checkbox("GPU-friendly models only")
    cpu_friendly_only = cpu_only.checkbox("CPU-friendly model classes only")
    sort_order = sort_column.selectbox(
        "Sort recommendations",
        ["Compatibility, then smaller downloads", "Smallest download first", "Largest download first"],
    )

    recommendations = recommend_models(
        hardware,
        context_tokens=context_tokens,
        categories=categories,
        gpu_friendly_only=gpu_friendly_only,
        cpu_friendly_only=cpu_friendly_only,
        maximum_parameters_b=maximum_parameters,
    )
    if sort_order == "Smallest download first":
        recommendations.sort(key=lambda model: (model["download_gb"], model["fit_rank"]))
    elif sort_order == "Largest download first":
        recommendations.sort(key=lambda model: (-model["download_gb"], model["fit_rank"]))
    st.caption(
        f"Showing {len(recommendations)} curated models. Metadata comes from the "
        "linked Ollama model library pages; download sizes are those published for "
        "the selected tags and may change upstream."
    )

    if not recommendations:
        st.warning("No catalogue entries match the selected filters and parameter limit.")
    else:
        for start in range(0, len(recommendations), 3):
            cards = st.columns(3)
            for slot, model in enumerate(recommendations[start:start + 3]):
                with cards[slot]:
                    with st.container(border=True):
                        st.subheader(model["name"])
                        if model["fit"] == "Excellent Fit":
                            st.success(model["fit"])
                        elif model["fit"] == "Good Fit":
                            st.info(model["fit"])
                        elif model["fit"] == "Possible with CPU Offloading":
                            st.warning(model["fit"])
                        else:
                            st.error(model["fit"])
                        st.caption(
                            f'{model["family"]} · {model["parameters_b"]:g}B · '
                            f'{model["quantization"]}'
                        )
                        recommended_context = (
                            f'{model["recommended_context"]:,} tokens'
                            if model["recommended_context"]
                            else "Not feasible"
                        )
                        st.markdown(
                            f'**Download:** {model["download_gb"]:.2f} GB  \n'
                            f'**Estimated RAM:** {model["ram_gb"]:.2f} GB  \n'
                            f'**Estimated VRAM:** {model["vram_gb"]:.2f} GB  \n'
                            f'**Evaluated context:** {model["context_tokens"]:,} tokens  \n'
                            f'**Recommended context:** {recommended_context}  \n'
                            f'**Inference placement:** {model["gpu_mode"]}'
                        )
                        st.caption(f'Performance outlook: {model["performance_category"]}')
                        st.caption(model["explanation"])
                        st.markdown(f'[Official model metadata ↗]({model["url"]})')
                        st.code(f'ollama pull {model["tag"]}', language="powershell")

    st.markdown("#### Compare models")
    model_names = [model["name"] for model in recommendations]
    selected_names = st.multiselect(
        "Select models to compare",
        model_names,
        default=model_names[: min(3, len(model_names))],
    )
    selected_models = [
        model for model in recommendations if model["name"] in selected_names
    ]
    if selected_models:
        comparison = pd.DataFrame(
            [
                {
                    "Model": model["name"],
                    "Parameters (B)": model["parameters_b"],
                    "Quantization": model["quantization"],
                    "Download (GB)": model["download_gb"],
                    "RAM estimate (GB)": model["ram_gb"],
                    "VRAM estimate (GB)": model["vram_gb"],
                    "Context (tokens)": (
                        model["recommended_context"] or "Not feasible"
                    ),
                    "Compatibility": model["fit"],
                    "Inference outlook": model["performance_category"],
                }
                for model in selected_models
            ]
        )
        st.dataframe(comparison, width="stretch", hide_index=True)

    st.markdown("#### Optional local Ollama inventory")
    if st.button("Check locally installed Ollama models"):
        st.session_state.ollama_inventory = get_installed_models()
    inventory = st.session_state.get("ollama_inventory")
    if inventory:
        if inventory["available"]:
            st.success(inventory["message"])
            if inventory["models"]:
                st.dataframe(
                    pd.DataFrame(inventory["models"]), width="stretch", hide_index=True
                )
                installed_names = {item["name"] for item in inventory["models"]}
                st.caption(
                    "Installed model names are compared with local recommendations "
                    "by exact tag/name when the names match."
                )
                for recommendation in selected_models:
                    if recommendation["tag"] in installed_names:
                        st.markdown(f'✓ **{recommendation["name"]}** is installed locally.')
            else:
                st.info("Ollama is available, but no models are installed.")
        else:
            st.info(inventory["message"])
    st.caption(
        "This page never downloads or starts a model. Copy a displayed `ollama pull` "
        "command only if you choose to run it yourself."
    )


def main():
    st.sidebar.markdown('<p class="eyebrow">CLOUD OPS / LIVE</p>', unsafe_allow_html=True)
    st.sidebar.title("CloudPulse AI")
    page = st.sidebar.radio("Navigation", PAGES, label_visibility="collapsed")
    st.sidebar.divider()
    st.sidebar.caption("REAL local telemetry · optional read-only cloud")

    try:
        history, snapshot = get_context()
        bundle = load_model()
    except (FileNotFoundError, ValueError, OSError) as error:
        st.error(f"Could not initialize the demo: {error}")
        st.info("From the project folder run: `python -m models.train_model`")
        st.stop()

    st.markdown('<p class="eyebrow">CLOUDPULSE AI · OPERATIONS CONSOLE</p>', unsafe_allow_html=True)

    if page == "Overview":
        st.title("CloudPulse AI · Resource Overview")
        st.caption("Local device telemetry is real; predictive-training and example workload data remain synthetic.")
        live_hardware_panel()
        st.subheader("Retained ML workload forecast · synthetic sample")
        st.caption(
            "This Random Forest example uses the project's generated workload dataset; "
            "it is separate from the live local-device telemetry above."
        )
        left, right = st.columns([1.5, 1])
        left.plotly_chart(
            utilization_line(history.tail(48), "current_cpu", "Recent CPU workload"),
            width="stretch",
        )
        right.plotly_chart(utilization_comparison(snapshot), width="stretch")
        predicted = latest_prediction(snapshot)
        st.subheader("AI capacity outlook")
        st.info(
            f"Random Forest predicts **{predicted:.1f}%** CPU utilization for the next "
            "synthetic interval from a synthetic sample. Open AI Predictions to change its inputs."
        )

    elif page == "Live Monitoring":
        st.title("Live Monitoring")
        live_hardware_panel()
        render_cloudwatch()

    elif page == "AI Predictions":
        st.title("AI Performance Predictions")
        st.caption(
            "The saved Random Forest predicts from the form's workload values. "
            "Live host monitoring is shown separately and is not mislabeled as cloud metrics."
        )
        with st.form("prediction_form"):
            first, second, third = st.columns(3)
            cpu = first.slider("Current CPU usage (%)", 0.0, 100.0, float(snapshot["cpu"]))
            ram = second.slider("RAM usage (%)", 0.0, 100.0, float(snapshot["ram"]))
            network = third.slider(
                "Network usage (%)", 0.0, 100.0, float(snapshot["network"])
            )
            fourth, fifth, sixth = st.columns(3)
            disk = fourth.slider("Disk usage (%)", 0.0, 100.0, float(snapshot["disk"]))
            requests = fifth.number_input(
                "Incoming requests", min_value=0, max_value=1_000_000,
                value=int(snapshot["incoming_requests"]), step=100,
            )
            previous_cpu = sixth.slider(
                "Previous CPU usage (%)", 0.0, 100.0, float(snapshot["previous_cpu"])
            )
            submitted = st.form_submit_button("Predict future performance", type="primary")
        if submitted:
            try:
                predicted = predict_cpu(
                    {
                        "current_cpu": cpu, "ram": ram, "network": network, "disk": disk,
                        "incoming_requests": requests, "previous_cpu": previous_cpu,
                    }
                )
                custom_snapshot = {
                    "cpu": cpu, "ram": ram, "network": network, "disk": disk,
                    "incoming_requests": requests, "previous_cpu": previous_cpu,
                }
                st.session_state.last_prediction = predicted
                st.session_state.last_custom_snapshot = custom_snapshot
            except (ValueError, FileNotFoundError) as error:
                st.error(f"Prediction failed: {error}")
        if "last_prediction" in st.session_state:
            show_prediction_summary(
                st.session_state.last_custom_snapshot, st.session_state.last_prediction
            )
        else:
            st.info("Set the workload values, then select **Predict future performance**.")

    elif page == "Configuration Optimizer":
        st.title("Configuration Optimizer")
        st.caption("Recommendations for the existing simulated cloud workload example.")
        predicted = latest_prediction(snapshot)
        result = recommend_configuration(
            predicted, snapshot["ram"], snapshot["incoming_requests"], CURRENT_CONFIGURATION
        )
        st.metric("Optimization assessment", result["status"])
        show_recommendations(result)

    elif page == "Cost Analytics":
        st.title("Cost Analytics")
        st.warning(
            "All amounts below are simulated estimates using fixed demo rates. "
            "This project is not connected to a cloud provider or billing API."
        )
        predicted = latest_prediction(snapshot)
        result = recommend_configuration(
            predicted, snapshot["ram"], snapshot["incoming_requests"], CURRENT_CONFIGURATION
        )
        costs = estimate_cost(CURRENT_CONFIGURATION, result["suggested"], snapshot)
        metric_row(
            [
                ("Current monthly estimate", f'${costs["current_monthly"]:,.2f}', "simulated"),
                ("Recommended monthly estimate", f'${costs["recommended_monthly"]:,.2f}', "simulated"),
                ("Potential savings", f'${costs["potential_savings"]:,.2f}', "floor at $0"),
                ("Utilization efficiency", f'{costs["efficiency"]:.1f}%', "demo score"),
            ]
        )
        st.markdown(f"**Illustrative rates:** {costs['rates']}")
        st.markdown(f"**Sizing assessment:** {result['status']}")
        for reason in result["reasons"]:
            st.write(f"- {reason}")
        st.caption(
            "Savings are shown only when the recommendation costs less; a scale-up may "
            "increase the simulated monthly estimate."
        )

    elif page == "Model Performance":
        st.title("Model Performance")
        metrics = bundle["metrics"]
        metric_row(
            [
                ("Mean absolute error", f'{metrics["mae"]:.2f} pp', "lower is better"),
                ("Root mean squared error", f'{metrics["rmse"]:.2f} pp', "lower is better"),
                ("R² score", f'{metrics["r2"]:.3f}', "closer to 1 is better"),
            ]
        )
        metric_row(
            [
                ("Training rows", f'{metrics["train_rows"]:,}', "80% split"),
                ("Test rows", f'{metrics["test_rows"]:,}', "held-out 20%"),
                ("Trees", str(metrics["n_estimators"]), "Random Forest"),
            ]
        )
        test_indices = bundle.get("test_indices", [])
        test_data = history.loc[test_indices].head(180).copy()
        if test_data.empty:
            st.error("The model artifact does not contain its held-out test sample.")
            st.stop()
        st.plotly_chart(
            actual_vs_predicted(test_data, predict_many(test_data)),
            width="stretch",
        )
        st.caption(
            "Metrics are from a fixed held-out test split. The chart compares generated "
            "targets with model predictions for the displayed sample."
        )

    elif page == "AI Model Compatibility Analyzer":
        render_model_compatibility()

    elif page == "About":
        st.title("About CloudPulse AI")
        st.markdown(
            """
            **CloudPulse AI** combines local machine monitoring, an existing
            Random Forest workload predictor, cloud configuration guidance, and a
            local AI-model hardware compatibility estimator.

            - **Local metrics:** REAL host CPU, memory, disk, network, and optional
              NVIDIA telemetry sampled with psutil and nvidia-smi.
            - **Cloud metrics:** optional, explicitly configured read-only EC2 CPU
              from AWS CloudWatch. Without it, local metrics are not cloud metrics.
            - **ML and cloud cost demo:** the existing Random Forest uses a generated
              6,000-record dataset; cloud capacity and price recommendations remain
              simulated and are never applied to infrastructure.
            - **Model catalogue:** curated Ollama model tags and sizes link to official
              metadata pages. Hardware fit and memory requirements are estimates.

            ### How the prediction works
            Each record supplies current CPU, RAM, network, disk, incoming requests, and
            previous CPU. A Random Forest averages predictions from many decision trees
            trained on examples with known future CPU. The model is evaluated on records
            held out from training; MAE and RMSE describe typical error in percentage
            points, while R² measures explained variation.

            ### Compatibility-estimator limitations
            Model residency uses conservative estimates for quantized weights, KV cache,
            runtime overhead, currently available RAM/VRAM, and disk download headroom.
            It is not a hardware benchmark, does not guarantee tokens per second, and
            cannot account for every backend, driver, GPU architecture, or model build.
            Ollama integration only checks its local tags API; downloads require a
            separate user action.

            ### Privacy and safety
            Hardware metrics are read locally by the app process. AWS credentials are
            obtained from the AWS SDK credential chain/profile and are not requested in
            dashboard text fields. CloudWatch calls occur only after opt-in and query
            read-only EC2 CPU metrics. Ollama requests target localhost only. No model
            is automatically downloaded or run.
            """
        )


if __name__ == "__main__":
    main()
