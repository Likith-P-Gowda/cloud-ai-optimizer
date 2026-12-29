"use client";

import { useEffect, useState } from "react";
import { ArrowDownRight, ArrowUpRight, Boxes, Cpu, MemoryStick, SlidersHorizontal, Sparkles } from "lucide-react";
import { api, json } from "@/lib/api";
import type { Overview, Recommendation } from "@/lib/types";
import { ConfigurationComparison } from "@/components/configuration-comparison";
import { MetricCard } from "@/components/metric-card";
import { PageHeading, Panel, SourcePill } from "@/components/ui";

type OptimizerResult = Recommendation & {
  costs: { current_monthly: number; recommended_monthly: number; potential_savings: number; efficiency: number; rates: string };
};

export default function OptimizerPage({ overview }: { overview: Overview | null }) {
  const [cpu, setCpu] = useState(overview?.prediction.predicted_cpu ?? 45);
  const [ram, setRam] = useState(overview?.workload.ram ?? 52);
  const [requests, setRequests] = useState(overview?.workload.incoming_requests ?? 1800);
  const [recommendation, setRecommendation] = useState<OptimizerResult | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (overview && !recommendation) {
      setCpu(overview.prediction.predicted_cpu);
      setRam(overview.workload.ram);
      setRequests(overview.workload.incoming_requests);
    }
  }, [overview, recommendation]);

  async function optimize(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      setRecommendation(await api<OptimizerResult>("/configuration", json({ predicted_cpu: cpu, ram, incoming_requests: requests })));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The capacity recommendation failed.");
    } finally {
      setLoading(false);
    }
  }

  const active = recommendation ?? overview?.configuration;
  return (
    <>
      <PageHeading eyebrow="Workspace / capacity planning" title="Right-size the next move." description="A transparent threshold engine compares a simulated current cloud shape with a suggested shape. It never applies a change to an account." action={<SourcePill tone="amber">SIMULATED GUIDANCE</SourcePill>} />
      <div className="grid grid-2">
        <Panel title="Tune a workload scenario" description="Adjust the values to recalculate sizing guidance">
          <form onSubmit={optimize}>
            <div className="field" style={{ marginBottom: 17 }}>
              <label htmlFor="capacity-cpu">Predicted CPU · {cpu.toFixed(1)}%</label>
              <input id="capacity-cpu" className="range-input" type="range" min="0" max="100" step="0.5" value={cpu} onChange={(event) => setCpu(Number(event.target.value))} />
            </div>
            <div className="field" style={{ marginBottom: 17 }}>
              <label htmlFor="capacity-ram">RAM utilization · {ram.toFixed(1)}%</label>
              <input id="capacity-ram" className="range-input" type="range" min="0" max="100" step="0.5" value={ram} onChange={(event) => setRam(Number(event.target.value))} />
            </div>
            <div className="field">
              <label htmlFor="capacity-requests">Incoming requests / interval</label>
              <input id="capacity-requests" className="input mono" type="number" min="0" max="1000000" step="100" value={requests} onChange={(event) => setRequests(Number(event.target.value))} />
            </div>
            <button type="submit" className="button button-primary" style={{ marginTop: 17 }} disabled={loading}><SlidersHorizontal size={13} />{loading ? "Recalculating…" : "Recalculate recommendation"}</button>
          </form>
          {error && <div className="error-box section-space" role="alert">{error}</div>}
          <div className="note" style={{ marginTop: 16 }}><Sparkles size={14} />CPU ≥80% suggests added vCPU; RAM ≥85% suggests a RAM upgrade. Horizontal scaling follows the documented request thresholds.</div>
        </Panel>
        <div className="grid" style={{ alignContent: "start" }}>
          {active ? <ConfigurationComparison recommendation={active} title={recommendation ? "Updated recommendation" : "Current workload recommendation"} /> : <div className="empty-state">Capacity guidance is loading.</div>}
          {active && <div className="grid grid-3">
            <MetricCard label="vCPU" value={`${active.suggested.vcpu}`} caption={`from ${active.current.vcpu} per replica`} icon="cpu" />
            <MetricCard label="RAM" value={`${active.suggested.ram_gb} GB`} caption={`from ${active.current.ram_gb} GB per replica`} icon="memory" />
            <MetricCard label="Replicas" value={`${active.suggested.replicas}`} caption={`from ${active.current.replicas} simulated`} icon="requests" />
          </div>}
        </div>
      </div>
      {active && (
        <div className="grid grid-2 section-space">
          <Panel title="Capacity decision" description="The sizing engine calls out the specific resource trigger">
            <div className="grid" style={{ gap: 12 }}>
              <Decision icon={<Cpu size={15} />} label="CPU capacity" enabled={active.cpu_increase} yes="Increase recommended" no="Current CPU capacity is sufficient" />
              <Decision icon={<MemoryStick size={15} />} label="RAM capacity" enabled={active.ram_upgrade} yes="RAM upgrade recommended" no="Current RAM is sufficient" />
              <Decision icon={<Boxes size={15} />} label="Horizontal scale" enabled={active.horizontal_scaling} yes="Add a simulated replica" no="Current replica count is sufficient" />
              <Decision icon={active.over_provisioned ? <ArrowDownRight size={15} /> : <ArrowUpRight size={15} />} label="Utilization" enabled={!active.over_provisioned} yes={active.status} no="Potentially over-provisioned" />
            </div>
          </Panel>
          <Panel title="Planning guardrails" description="What this estimate is—and is not">
            <div className="note"><Sparkles size={14} />Threshold-based configuration guidance with visible reasons. It does not account for a cloud provider’s service-specific SKU, quotas, commitments, or regional price differences.</div>
            <div className="note" style={{ marginTop: 10 }}>Monthly cost figures are illustrative estimates derived from the app’s fixed demo rates, not provider billing.</div>
          </Panel>
        </div>
      )}
      <p className="footer-note">The current configuration (4 vCPU, 16 GB RAM, 2 replicas) and recommendation thresholds are the original project’s simulation defaults.</p>
    </>
  );
}

function Decision({ icon, label, enabled, yes, no }: { icon: React.ReactNode; label: string; enabled: boolean; yes: string; no: string }) {
  return <div className="metric-top"><span style={{ display: "flex", alignItems: "center", gap: 8 }}>{icon}{label}</span><SourcePill tone={enabled ? "indigo" : "neutral"}>{enabled ? yes : no}</SourcePill></div>;
}
