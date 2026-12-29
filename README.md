# CloudPulse AI

CloudPulse AI is a local Python/Streamlit dashboard for monitoring the computer
running it, predicting a synthetic cloud-workload CPU metric with the project's
persisted Random Forest model, and estimating hardware fit for selected local AI
models.

## What is real and what is simulated?

- **REAL local host readings:** CPU/RAM/disk/network come from `psutil`. NVIDIA GPU
  utilization, temperature, and dedicated VRAM come from `nvidia-smi` when an NVIDIA
  driver/tool is installed. Other GPUs are not misreported as NVIDIA devices.
- **Optional REAL cloud reading:** after explicit opt-in and instance/region selection,
  AWS CloudWatch can return read-only EC2 CPU utilization using the local AWS SDK
  credential chain or a named profile.
- **SIMULATED ML workload and cloud sizing:** the existing 6,000-row generated
  workload, Random Forest examples, infrastructure recommendations, and demo prices
  remain illustrative; no real cloud resources are changed.
- **Curated model catalogue:** model tags, nominal parameter counts, quantization
  labels, download sizes, and context limits link to the official Ollama library.
  Published model metadata can change; compatibility memory figures are estimates,
  not vendor guarantees or throughput benchmarks.

## Project features

- **Overview:** live local system metrics plus a clearly separated sample forecast
  from the synthetic ML workload.
- **Live Monitoring:** periodic local CPU, RAM, disk/storage, network-throughput and
  optional NVIDIA telemetry with Plotly session history; optional read-only CloudWatch.
- **AI Predictions:** the existing Random Forest predicts next-interval CPU from
  adjustable workload inputs.
- **Configuration Optimizer / Cost Analytics:** retains explainable demonstration
  thresholds and simulated monthly cost estimates.
- **Model Performance:** held-out MAE, RMSE, R², and actual-vs-predicted chart.
- **AI Model Compatibility Analyzer:** hardware auto-detect or manual profile, sourced
  Ollama catalogue, resource-fit classifications, comparison, filters, hardware
  upgrade guidance, and optional localhost Ollama installed-model inventory.
- **About:** scope, algorithm, and privacy/safety notes.

## Technologies and structure

Python, Streamlit, Scikit-learn, Pandas, NumPy, Plotly, Joblib, psutil, and boto3 for
the optional AWS CloudWatch feature.

```text
cloud-ai-optimizer/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── data/
│   ├── generate_dataset.py
│   └── cloud_utilization.csv
├── models/
│   ├── train_model.py
│   ├── saved_model.joblib
│   └── model_metrics.json
├── services/
│   ├── hardware_monitor.py
│   ├── model_compatibility.py
│   ├── cloud_monitoring.py
│   ├── ollama.py
│   ├── prediction.py
│   ├── monitoring.py
│   ├── optimization.py
│   └── cost_analysis.py
├── components/
│   ├── charts.py
│   └── metrics.py
└── tests/
```

## Install and run on Windows 11

Open the repository folder in VS Code and use its PowerShell terminal. Python 3.10+
is supported.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m models.train_model
python -m streamlit run app.py --server.address 127.0.0.1
```

If PowerShell prevents environment activation:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m models.train_model
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open Streamlit's local URL, normally `http://127.0.0.1:8501`. Binding to `127.0.0.1`
keeps this local dashboard off the network.

The training command creates the synthetic CSV, model artifact, and metrics JSON if
they are missing. The existing trained model is preserved when only launching the
dashboard.

## Real local hardware monitoring

`services/hardware_monitor.py` uses `psutil` for CPU utilization/name/core counts,
RAM, system-drive capacity/free space, OS information, network I/O counters, and
upload/download throughput measured from counter deltas. First network throughput
sample says “Sampling…” until a second real counter reading exists.

Every three seconds, only the Streamlit monitoring fragment re-renders; the entire
app and ML training pipeline do not rerun. The chart keeps up to 120 readings in the
current browser session. This is host-local telemetry, not AWS/Azure metrics.

When `nvidia-smi` is found, the service queries the first NVIDIA GPU for its name,
dedicated VRAM total/free/used, utilization, and temperature. If no compatible
`nvidia-smi`/driver/device is available, GPU readings show `N/A` with an explanation.
No GPU is assumed; a non-NVIDIA accelerator can be entered in the analyzer's manual
hardware profile if its VRAM capacity is known.

## Optional AWS CloudWatch

The Live Monitoring page always shows local hardware first. With the opt-in checkbox
off, it displays:

> No real cloud connection configured. Displaying local hardware metrics.

To query an EC2 metric, install/configure the AWS CLI/SDK credential profile locally,
then opt in and provide a region, optional profile name, and EC2 instance ID. The
dashboard uses `boto3` and calls CloudWatch `GetMetricStatistics` for
`AWS/EC2:CPUUtilization`; no access key is requested in the app. The IAM identity
needs read-only `cloudwatch:GetMetricStatistics` permission and access to that
account's metrics. The feature makes no changes. It is not an Azure integration.

## Local AI model compatibility

Click **Auto Detect Hardware** to read current CPU cores/threads, system RAM/free RAM,
system-drive storage, OS, and supported NVIDIA GPU/VRAM data. If detection is
unavailable, use the manual hardware form; manual values are marked as user-provided.
The app does not infer a GPU from CPU or assume a GPU exists.

The local catalogue links to maintained Ollama model pages for Qwen, Qwen Coder,
Llama, Gemma, Phi, DeepSeek-R1, and Mistral variants. Model-family/size tags,
published download sizes, quantization, and context information come from those
linked pages. Some tag summaries don't state an exact quantization; those entries say
so explicitly rather than claiming a specific quant level. The catalogue is
maintained in `services/model_compatibility.py`; it is not an always-current live
Ollama/Hugging Face metadata query.

### Conservative compatibility estimate

For each quantized model/tag and selected context, the analyzer estimates:

- model weights from the linked tag's published download size, with a memory reserve;
- KV-cache memory as a parameter-count/context-length estimate;
- separate runtime memory reserves for GPU and system RAM;
- disk headroom above the listed model download size;
- the currently free (not total) GPU VRAM and available host RAM, leaving additional
  headroom for the OS and other applications.

It classifies each entry as **Excellent Fit**, **Good Fit**, **Possible with CPU
Offloading**, or **Not Recommended**. The chosen context can be lower than the
catalogue's native context when available memory is limited. Placement and
performance outlooks are heuristics, not measured speed or promises. Model backends,
driver versions, GPU architecture, KV-cache format, concurrent workloads, and
quantized builds all affect actual behavior.

The recommendation cards include the source-linked model, family, parameter scale,
quantization metadata, published download size, estimated RAM/VRAM, recommended
context, compatibility explanation, inference placement, and a copyable
`ollama pull ...` command. The command is displayed only; the app never downloads or
starts a model automatically.

### Ollama installed-model check

Use **Check locally installed Ollama models** to query only
`http://127.0.0.1:11434/api/tags`. If the local API is unavailable, the page explains
that condition; it does not contact a remote Ollama server.

## Existing ML workflow

The generator makes 6,000 reproducible synthetic records with current CPU, RAM,
network, disk, incoming requests, previous CPU, and next-interval CPU. Scikit-learn
splits 80% training / 20% held-out test data and fits a 180-tree
`RandomForestRegressor`. MAE, RMSE, and R² are computed from the held-out split. The
trained model and feature metadata are persisted with Joblib, then loaded/cached for
inference.

A Random Forest averages numeric predictions made by many decision trees. This can
capture nonlinear relationships without feature scaling. MAE/RMSE are CPU
percentage-point errors; lower is better. R² measures fit relative to a mean-target
baseline; closer to 1 is generally better. A good score on synthetic data does not
prove accuracy for a real deployment.

The previous model artifact and the rest of the original prediction/optimization
pages remain in place. Local live host metrics and synthetic workload values are
intentionally separated in the UI.

## Tests

Run the focused service/model checks:

```powershell
python -m unittest discover -s tests -v
```

Tests cover the original ML path, live metric shape and no-NVIDIA fallback, model
memory/context estimates, CPU-only recommendations, offloading, disk capacity, and
compatibility sorting/filtering.

## Demonstration walkthrough

1. Start the dashboard and point out that local host metrics are real while the
   training dataset and cloud sizing examples are synthetic.
2. Show CPU/RAM/disk/network and NVIDIA GPU/VRAM data on **Overview** or **Live
   Monitoring**. Wait for the Plotly history to advance.
3. Show the separate CloudWatch panel. With no opt-in connection, read the local-only
   notice; explain that querying CloudWatch requires a local AWS profile and instance.
4. Open **AI Predictions**, change workload inputs, and submit to demonstrate the
   saved Random Forest inference.
5. On **Model Performance**, explain the 80/20 split and evaluation metrics.
6. On **AI Model Compatibility Analyzer**, click **Auto Detect Hardware**, then
   filter by Coding/Reasoning/Chat and compare candidate model memory estimates.
7. Explain CPU-only and GPU-offload recommendations, the context-dependent KV cache,
   and the local Ollama inventory check.
8. Show **Configuration Optimizer** and **Cost Analytics**, clarifying their
   simulated, non-applied recommendation and price assumptions.
9. Finish at **About** and state that no model is downloaded and no infrastructure
   changes are applied.

## Viva questions

**Why use a Random Forest regressor?**  
The target is numeric CPU utilization. A forest averages decision-tree outputs and
can represent nonlinear patterns without feature scaling.

**Why include KV cache in the local model estimates?**  
Inference context requires additional key/value memory; longer context increases the
estimate even when weights stay the same.

**Why not compare parameter count directly with VRAM?**  
Quantized model weights, context cache, runtime allocations, free GPU memory, and
host memory all affect whether a model can load.

**Does the dashboard show real cloud metrics?**  
Only after explicit CloudWatch opt-in and a successful read-only AWS request. Otherwise
it says local hardware metrics and never labels them as cloud telemetry.

**Does model fit guarantee a certain speed?**  
No. The classifications are conservative capacity heuristics, not benchmarks or
throughput guarantees.

**Will Ollama download a recommended model?**  
No. It lists locally installed models and shows a pull command for the user to run
only if desired.
