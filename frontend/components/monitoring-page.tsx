"use client";

import { useMemo, useState } from "react";
import { Activity, Cloud, Cpu, HardDrive, MemoryStick, Network, RefreshCw, ShieldCheck } from "lucide-react";
import { TrendChart } from "@/components/charts";
import { MetricCard } from "@/components/metric-card";
import { api, json, pretty } from "@/lib/api";
import type { HardwareSample, Monitoring } from "@/lib/types";
import { PageHeading, Panel, SourcePill } from "@/components/ui";

function formatTime(value?: string) {
  return value ? new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "Sampling";
}

export default function MonitoringPage({ monitoring, refresh }: { monitoring: Monitoring | null; refresh: () => void }) {
  const [windowSize, setWindowSize] = useState(60);
  const [region, setRegion] = useState("us-east-1");
  const [instance, setInstance] = useState("");
  const [profile, setProfile] = useState("");
  const [cloudResult, setCloudResult] = useState<Record<string, string | number> | null>(null);
  const [cloudError, setCloudError] = useState("");
  const [querying, setQuerying] = useState(false);
  const sample = monitoring?.sample;
  const history = useMemo(() => (monitoring?.history ?? []).slice(-windowSize), [monitoring, windowSize]);
  const actualData = history.map((item, index) => ({
    ...item,
    sample: item.timestamp ? formatTime(item.timestamp) : `#${index + 1}`,
    vram_used: item.gpu_used_vram_gb,
    network_upload_mbps: item.network_upload_mbps,
    network_download_mbps: item.network_download_mbps,
  }));
  const networkExists = actualData.some((row) => row.network_upload_mbps !== null || row.network_download_mbps !== null);
  const gpuExists = actualData.some((row) => row.gpu_utilization_percent !== null);
  const vramExists = actualData.some((row) => row.vram_used !== null);

  async function queryCloudwatch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setCloudError("");
    setCloudResult(null);
    setQuerying(true);
    try {
      const result = await api<Record<string, string | number>>("/cloudwatch", json({ region, instance_id: instance, profile_name: profile }));
      setCloudResult(result);
    } catch (error) {
      setCloudError(error instanceof Error ? error.message : "CloudWatch query failed.");
    } finally {
      setQuerying(false);
    }
  }

  return (
    <>
      <PageHeading eyebrow="Workspace / live monitoring" title="The machine, as it is." description="A live reading of the computer running this application. Local telemetry is never presented as cloud-provider data." action={<button className="button" onClick={refresh}><RefreshCw size={13} /> Sample now</button>} />
      {sample ? (
        <>
          <div className="grid grid-4">
            <MetricCard label="CPU utilization" value={`${sample.cpu_utilization_percent.toFixed(1)}%`} caption={`${sample.cpu_name} · REAL local`} icon="cpu" color="#5746d8" values={actualData.map((item) => item.cpu_utilization_percent)} />
            <MetricCard label="System RAM" value={`${sample.ram_utilization_percent.toFixed(1)}%`} caption={`${sample.available_ram_gb.toFixed(1)} GB available of ${sample.total_ram_gb.toFixed(1)} GB`} icon="memory" color="#109aaf" values={actualData.map((item) => item.ram_utilization_percent)} />
            <MetricCard label="GPU utilization" value={sample.gpu_utilization_percent === null ? "Unavailable" : `${sample.gpu_utilization_percent.toFixed(0)}%`} caption={sample.gpu_name ?? sample.gpu_status} icon="gpu" color="#8375e8" values={actualData.map((item) => item.gpu_utilization_percent)} />
            <MetricCard label="Dedicated VRAM" value={sample.gpu_total_vram_gb === null ? "Unavailable" : `${pretty(sample.gpu_used_vram_gb)} / ${pretty(sample.gpu_total_vram_gb)} GB`} caption={sample.gpu_free_vram_gb === null ? sample.gpu_status : `${sample.gpu_free_vram_gb.toFixed(2)} GB available`} icon="memory" color="#7063d0" values={actualData.map((item) => item.gpu_used_vram_gb)} />
            <MetricCard label="Disk utilization" value={`${sample.disk_utilization_percent.toFixed(1)}%`} caption={`${sample.available_storage_gb.toFixed(1)} GB available on ${sample.system_drive}`} icon="disk" color="#17876c" values={actualData.map((item) => item.disk_utilization_percent)} />
            <MetricCard label="Network upload" value={sample.network_upload_mbps === null ? "Sampling" : `${sample.network_upload_mbps.toFixed(3)} Mbps`} caption="REAL · psutil byte counter delta" icon="network" color="#168ea0" values={actualData.map((item) => item.network_upload_mbps)} />
            <MetricCard label="Network download" value={sample.network_download_mbps === null ? "Sampling" : `${sample.network_download_mbps.toFixed(3)} Mbps`} caption="REAL · psutil byte counter delta" icon="network" color="#168ea0" values={actualData.map((item) => item.network_download_mbps)} />
            <MetricCard label="GPU temperature" value={sample.gpu_temperature_c === null ? "Unavailable" : `${sample.gpu_temperature_c.toFixed(0)} °C`} caption={sample.gpu_name ?? "NVIDIA telemetry only"} icon="gpu" color="#bb7a35" values={[]} />
          </div>

          <div className="grid grid-2 section-space">
            <Panel title="Processor timeline" description="Successive local psutil samples · not a cloud metric" action={<SourcePill tone="green">REAL</SourcePill>}>
              <TrendChart data={actualData} series={[{ key: "cpu_utilization_percent", label: "CPU utilization", color: "#5746d8", area: true }]} xKey="sample" />
            </Panel>
            <Panel title="Memory pressure" description="System RAM use measured on this host">
              <TrendChart data={actualData} series={[{ key: "ram_utilization_percent", label: "RAM utilization", color: "#109aaf", area: true }]} xKey="sample" />
            </Panel>
            <Panel title="GPU activity" description="NVIDIA nvidia-smi · if installed and available">
              {gpuExists ? <TrendChart data={actualData} series={[{ key: "gpu_utilization_percent", label: "GPU utilization", color: "#8070de", area: true }]} xKey="sample" /> : <div className="empty-state" style={{ height: 245 }}>No NVIDIA GPU telemetry is available. The chart intentionally shows no fabricated values.</div>}
            </Panel>
            <Panel title="Dedicated VRAM" description="Used device memory from nvidia-smi">
              {vramExists ? <TrendChart data={actualData} series={[{ key: "vram_used", label: "VRAM used (GB)", color: "#a15fbf", area: true }]} xKey="sample" percent={false} unit=" GB" /> : <div className="empty-state" style={{ height: 245 }}>No NVIDIA VRAM readings are available on this host.</div>}
            </Panel>
            <Panel title="Network traffic" description="Upload and download rates derived from actual psutil counter deltas">
              {networkExists ? <TrendChart data={actualData} series={[{ key: "network_upload_mbps", label: "Upload Mbps", color: "#bd7c2d", area: true }, { key: "network_download_mbps", label: "Download Mbps", color: "#148a98" }]} xKey="sample" percent={false} unit=" Mbps" /> : <div className="empty-state" style={{ height: 245 }}>Sampling real byte counters. Throughput appears after successive samples.</div>}
            </Panel>
            <Panel title="System and device facts" description="Hardware information returned by this computer">
              <div className="grid" style={{ gap: 12 }}>
                <div className="metric-top"><span><Cpu size={13} /> Processor</span><strong>{sample.cpu_name}</strong></div>
                <div className="metric-top"><span><MemoryStick size={13} /> Cores / threads</span><strong className="mono">{sample.cpu_cores} / {sample.cpu_threads}</strong></div>
                <div className="metric-top"><span><HardDrive size={13} /> Storage</span><strong className="mono">{sample.available_storage_gb.toFixed(1)} GB free / {sample.total_storage_gb.toFixed(1)} GB</strong></div>
                <div className="metric-top"><span><GaugeIcon /> GPU</span><strong>{sample.gpu_name ?? "NVIDIA telemetry unavailable"}</strong></div>
                <div className="metric-top"><span><Activity size={13} /> Operating system</span><strong>{sample.operating_system}</strong></div>
                <div className="metric-caption">Last sampled {formatTime(sample.timestamp)} · {sample.gpu_status}</div>
              </div>
            </Panel>
          </div>
          <div className="section-heading section-space">
            <div><h2>History window</h2><p>{monitoring?.history.length ?? 0} in-memory real samples from this API process</p></div>
            <select className="select" aria-label="Monitoring history window" style={{ width: 130 }} value={windowSize} onChange={(event) => setWindowSize(Number(event.target.value))}>
              {[15, 30, 60, 120, 240].map((size) => <option value={size} key={size}>Last {size}</option>)}
            </select>
          </div>
        </>
      ) : <div className="empty-state">Waiting for the local hardware sample…</div>}

      <Panel title="Cloud metrics are a separate connection" description="Optional AWS CloudWatch query · read-only · requires an AWS profile already configured on this machine" className="section-space">
        <div className="note"><Cloud size={14} />{monitoring?.cloud_status ?? "No real cloud connection configured. Displaying local hardware metrics."} Local CPU/RAM/GPU readings above are not cloud metrics.</div>
        <form onSubmit={queryCloudwatch} className="form-grid" style={{ marginTop: 16 }}>
          <div className="field"><label htmlFor="cw-region">AWS region</label><input id="cw-region" className="input" value={region} onChange={(event) => setRegion(event.target.value)} placeholder="us-east-1" required /></div>
          <div className="field"><label htmlFor="cw-instance">EC2 instance ID</label><input id="cw-instance" className="input mono" value={instance} onChange={(event) => setInstance(event.target.value)} placeholder="i-0123456789abcdef0" required /></div>
          <div className="field"><label htmlFor="cw-profile">AWS profile (optional)</label><input id="cw-profile" className="input" value={profile} onChange={(event) => setProfile(event.target.value)} placeholder="default credential chain" /></div>
          <div style={{ gridColumn: "1 / -1" }}><button className="button button-primary" type="submit" disabled={querying}><ShieldCheck size={14} />{querying ? "Querying read-only metric…" : "Query CloudWatch CPU"}</button></div>
        </form>
        {cloudError && <div className="error-box section-space" role="alert">{cloudError}</div>}
        {cloudResult && <div className="note section-space"><ShieldCheck size={14} /><span><strong>{String(cloudResult.source)}</strong> · {String(cloudResult.instance_id)} · {Number(cloudResult.cpu_utilization_percent).toFixed(2)}% CPU · {String(cloudResult.timestamp)}</span></div>}
        <p className="footer-note">Uses the local AWS SDK credential provider chain; no access keys are collected by this UI. The service only requests CloudWatch metric statistics after you submit this form.</p>
      </Panel>
    </>
  );
}

function GaugeIcon() {
  return <Activity size={13} />;
}
