"use client";

import dynamic from "next/dynamic";
import { Activity, ArrowRight, CircleAlert, Cpu, Gauge, MemoryStick, Network, Sparkles } from "lucide-react";
import type { HardwareSample, Insight, Monitoring, Overview, PredictionPoint } from "@/lib/types";
import { MetricCard } from "@/components/metric-card";
import { TrendChart } from "@/components/charts";
import { Panel, PageHeading, SectionHeading, SourcePill } from "@/components/ui";

const HeroScene = dynamic(() => import("@/components/hero-scene"), {
  ssr: false,
  loading: () => <div className="hero-scene"><div className="scene-fallback"><div className="scene-fallback-orbit" /></div></div>,
});

function timeLabel(value?: string) {
  if (!value) return "Waiting for telemetry";
  return new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export default function OverviewPage({
  overview,
  monitoring,
  performance,
  insights,
  navigate,
}: {
  overview: Overview | null;
  monitoring: Monitoring | null;
  performance: PredictionPoint[];
  insights: Insight[];
  navigate: (page: string) => void;
}) {
  if (!overview) return null;
  const hardware = monitoring?.sample ?? overview.hardware as HardwareSample;
  const history = monitoring?.history ?? [];
  const last = performance.slice(-24);
  const hasGpu = hardware.gpu_utilization_percent !== null && hardware.gpu_utilization_percent !== undefined;
  const healthHigh = hardware.cpu_utilization_percent >= 85 || hardware.ram_utilization_percent >= 90;
  const healthWatch = hardware.cpu_utilization_percent >= 70 || hardware.ram_utilization_percent >= 80;
  const health = healthHigh ? "Needs attention" : healthWatch ? "Watch" : "Stable";
  const localNet = hardware.network_upload_mbps === null || hardware.network_download_mbps === null
    ? "Sampling"
    : `${(hardware.network_upload_mbps + hardware.network_download_mbps).toFixed(2)} Mbps`;
  const spark = (key: keyof HardwareSample) => history.map((entry) => entry[key] as number | null);
  return (
    <>
      <div className="hero-card">
        <div className="hero-copy">
          <div className="eyebrow">Infrastructure intelligence · local-first</div>
          <h1>See the signal.<br /><span>Shape what comes next.</span></h1>
          <p>One clear view of your real machine, your model’s forecast, and the capacity decisions between them.</p>
          <div className="hero-actions">
            <button className="button button-primary" onClick={() => navigate("Live Monitoring")}><Activity size={14} /> Open live telemetry</button>
            <button className="button" onClick={() => navigate("AI Predictions")}>Explore a forecast <ArrowRight size={14} /></button>
          </div>
        </div>
        <HeroScene />
        <div className="hero-foot">
          <span>Abstract infrastructure visualization · not a telemetry chart</span>
          <span className="pulse-wave" aria-label="Animated abstract data pulse"><i /><i /><i /><i /><i /><i /><i /></span>
        </div>
      </div>

      <PageHeading
        eyebrow="Workspace / overview"
        title="Infrastructure, in context."
        description="Live host readings are real local telemetry. Forecasts and resource-planning examples are derived from the generated workload dataset."
        action={<SourcePill tone={healthHigh ? "rose" : healthWatch ? "amber" : "green"}><span className="health-dot" style={{ background: healthHigh ? "var(--rose)" : healthWatch ? "var(--amber)" : "var(--mint)", boxShadow: "none" }} /> {health} · local host</SourcePill>}
      />

      <div className="grid grid-4">
        <MetricCard label="CPU utilization" value={`${hardware.cpu_utilization_percent.toFixed(1)}%`} caption="REAL · local processor" icon="cpu" color="#5746d8" values={spark("cpu_utilization_percent")} tone={hardware.cpu_utilization_percent >= 85 ? "rose" : "indigo"} />
        <MetricCard label="System memory" value={`${hardware.ram_utilization_percent.toFixed(1)}%`} caption={`${hardware.available_ram_gb.toFixed(1)} GB currently available · REAL`} icon="memory" color="#109aaf" values={spark("ram_utilization_percent")} tone={hardware.ram_utilization_percent >= 88 ? "amber" : "indigo"} />
        <MetricCard label="GPU utilization" value={hasGpu ? `${hardware.gpu_utilization_percent!.toFixed(0)}%` : "Unavailable"} caption={hardware.gpu_name ?? "No NVIDIA telemetry detected"} icon="gpu" color="#8c66d8" values={spark("gpu_utilization_percent")} />
        <MetricCard label="Dedicated VRAM" value={hardware.gpu_total_vram_gb === null ? "Unavailable" : `${hardware.gpu_used_vram_gb?.toFixed(1) ?? "—"} / ${hardware.gpu_total_vram_gb.toFixed(1)} GB`} caption={hardware.gpu_free_vram_gb === null ? hardware.gpu_status : `${hardware.gpu_free_vram_gb.toFixed(1)} GB free · REAL`} icon="memory" color="#7365cf" values={spark("gpu_used_vram_gb")} />
        <MetricCard label="Network throughput" value={localNet} caption="REAL · psutil counter deltas" icon="network" color="#168ea0" values={spark("network_download_mbps")} />
        <MetricCard label="Disk utilization" value={`${hardware.disk_utilization_percent.toFixed(1)}%`} caption={`${hardware.available_storage_gb.toFixed(1)} GB available · REAL`} icon="disk" color="#198c6c" values={spark("disk_utilization_percent")} />
        <MetricCard label="Next CPU forecast" value={`${overview.prediction.predicted_cpu.toFixed(1)}%`} caption="SIMULATED · saved Random Forest" icon="prediction" color="#5746d8" values={last.map((point) => point.predicted_cpu)} badge="MODEL" />
        <MetricCard label="Incoming requests" value={overview.workload.incoming_requests.toLocaleString()} caption="SIMULATED · workload sample" icon="requests" color="#ba7b27" values={last.map((point) => point.current_cpu)} badge="SAMPLE" />
      </div>

      <div className="grid grid-2 section-space">
        <Panel title="Host performance pulse" description="Real samples collected from this computer · refreshes every 3 seconds" action={<SourcePill tone="green">REAL · local</SourcePill>}>
          <TrendChart
            data={history.map((item, index) => ({ ...item, time: timeLabel(item.timestamp).slice(0, 5) || index }))}
            series={[{ key: "cpu_utilization_percent", label: "CPU", color: "#5746d8", area: true }, { key: "ram_utilization_percent", label: "RAM", color: "#109aaf" }]}
            xKey="time"
          />
        </Panel>
        <Panel title="Forecast meets observed workload" description="Future CPU from the saved model against the dataset’s held-out target" action={<SourcePill tone="amber">SIMULATED</SourcePill>}>
          <TrendChart data={last.map((point) => ({ ...point, window: `#${point.sample}` }))} series={[{ key: "actual_cpu", label: "Observed future CPU", color: "#109aaf" }, { key: "predicted_cpu", label: "Model forecast", color: "#5746d8", area: true }]} xKey="window" />
        </Panel>
      </div>

      <div className="grid grid-2 section-space">
        <Panel title="Host health" description={`${hardware.operating_system} · ${hardware.cpu_name}`}>
          <div className="grid" style={{ gap: 12 }}>
            {[
              { label: "Processor", value: hardware.cpu_utilization_percent, detail: `${hardware.cpu_cores} cores · ${hardware.cpu_threads} threads`, color: "#5746d8" },
              { label: "Memory", value: hardware.ram_utilization_percent, detail: `${hardware.available_ram_gb.toFixed(1)} GB available of ${hardware.total_ram_gb.toFixed(1)} GB`, color: "#109aaf" },
              { label: "System drive", value: hardware.disk_utilization_percent, detail: `${hardware.available_storage_gb.toFixed(1)} GB free`, color: "#17876c" },
            ].map((item) => (
              <div key={item.label}>
                <div className="metric-top"><span>{item.label}</span><strong className="mono">{item.value.toFixed(1)}%</strong></div>
                <div className="meter" style={{ margin: "8px 0 5px" }}><span style={{ width: `${Math.min(100, item.value)}%`, background: item.color }} /></div>
                <div className="metric-caption">{item.detail}</div>
              </div>
            ))}
          </div>
          <div className="note" style={{ marginTop: 16 }}><CircleAlert size={14} />The local host is not an AWS or Azure instance. Optional CloudWatch is a separate, explicit read-only query.</div>
        </Panel>
        <Panel title="Signal worth a closer look" description="Rule-based observations grounded in measurements or explicitly simulated workload data" action={<button className="button button-quiet" onClick={() => navigate("AI Insights")}>All insights <ArrowRight size={13} /></button>}>
          <div className="grid" style={{ gap: 9 }}>
            {insights.slice(0, 3).map((insight) => (
              <div className={`insight-card ${insight.severity}`} key={`${insight.metric}-${insight.title}`}>
                <div className="insight-top">
                  <div><SourcePill tone={insight.source.startsWith("REAL") ? "green" : "amber"}>{insight.source.startsWith("REAL") ? "MEASURED" : "SIMULATED"}</SourcePill><h3>{insight.title}</h3></div>
                  <Sparkles size={15} color="var(--accent)" />
                </div>
                <p>{insight.explanation}</p>
                <div className="insight-evidence">{insight.evidence}</div>
              </div>
            ))}
            {!insights.length && <div className="empty-state">Insights appear after the first real hardware sample.</div>}
          </div>
        </Panel>
      </div>

      <p className="footer-note">Last local sample: {timeLabel(hardware.timestamp)} · incoming request volume and CPU forecasts are synthetic examples · no infrastructure changes are applied.</p>
    </>
  );
}
