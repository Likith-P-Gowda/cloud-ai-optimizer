export type Hardware = {
  source: string;
  cpu_name: string;
  cpu_cores: number;
  cpu_threads: number;
  cpu_utilization_percent: number;
  total_ram_gb: number;
  available_ram_gb: number;
  ram_utilization_percent: number;
  system_drive: string;
  total_storage_gb: number;
  available_storage_gb: number;
  disk_utilization_percent: number;
  network_upload_mbps: number | null;
  network_download_mbps: number | null;
  gpu_name: string | null;
  gpu_count: number;
  gpu_total_vram_gb: number | null;
  gpu_free_vram_gb: number | null;
  gpu_used_vram_gb: number | null;
  gpu_utilization_percent: number | null;
  gpu_temperature_c: number | null;
  gpu_status: string;
  operating_system: string;
  network_bytes_sent: number;
  network_bytes_received: number;
  timestamp?: string;
  history_count?: number;
};

export type Workload = {
  source: string;
  cpu: number;
  ram: number;
  network: number;
  disk: number;
  incoming_requests: number;
  response_ms: number;
  status: string;
  previous_cpu: number;
};

export type Recommendation = {
  status: string;
  cpu_increase: boolean;
  ram_upgrade: boolean;
  horizontal_scaling: boolean;
  over_provisioned: boolean;
  current: { vcpu: number; ram_gb: number; replicas: number };
  suggested: { vcpu: number; ram_gb: number; replicas: number };
  reasons: string[];
};

export type Costs = {
  current_monthly: number;
  recommended_monthly?: number;
  optimized_monthly?: number;
  potential_savings: number;
  efficiency: number;
  rates: string;
  source?: string;
  history?: { sample: number; current_monthly: number; optimized_monthly: number; predicted_cpu: number }[];
};

export type Overview = {
  hardware: Hardware;
  workload: Workload;
  prediction: {
    predicted_cpu: number;
    source: string;
    performance_status: string;
    risk_level: string;
  };
  configuration: Recommendation;
  costs: Costs;
  model_dataset_rows: number;
};

export type HardwareSample = Hardware & { timestamp: string; history_count: number };

export type Monitoring = {
  source: string;
  sample: HardwareSample;
  history: HardwareSample[];
  cloud_status: string;
};

export type PredictionResult = {
  predicted_cpu: number;
  source: string;
  performance_status: string;
  risk_level: string;
  configuration: Recommendation;
  costs: Costs;
};

export type ModelFit =
  | "Excellent Fit"
  | "Good Fit"
  | "Possible with CPU Offloading"
  | "Not Recommended";

export type LocalModel = {
  name: string;
  family: string;
  tag: string;
  parameters_b: number;
  quantization: string;
  download_gb: number;
  native_context: number;
  categories: string[];
  url: string;
  fit: ModelFit;
  fit_rank: number;
  explanation: string;
  gpu_mode: string;
  gpu_fit: boolean;
  cpu_friendly: boolean;
  gpu_friendly: boolean;
  context_tokens: number;
  recommended_context: number;
  performance_category: string;
  disk_fits: boolean;
  ram_gb: number;
  vram_gb: number;
};

export type Insight = {
  severity: "high" | "medium" | "low";
  metric: string;
  title: string;
  explanation: string;
  evidence: string;
  action: string;
  source: string;
};

export type PredictionPoint = {
  sample: number;
  current_cpu: number;
  actual_cpu: number;
  predicted_cpu: number;
  ram: number;
  network: number;
  disk: number;
};

export type HardwareProfile = Partial<Hardware> & {
  source: string;
  cpu_name: string;
  cpu_cores: number;
  cpu_threads: number;
  total_ram_gb: number;
  available_ram_gb: number;
  total_storage_gb: number;
  available_storage_gb: number;
  operating_system: string;
  gpu_name: string | null;
  gpu_total_vram_gb: number | null;
  gpu_free_vram_gb: number | null;
  gpu_used_vram_gb?: number | null;
  gpu_utilization_percent?: number | null;
};
