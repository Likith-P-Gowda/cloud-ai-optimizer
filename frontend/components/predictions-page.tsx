"use client";

import { useEffect, useState } from "react";
import { ArrowRight, BrainCircuit, Gauge, Play, ShieldCheck } from "lucide-react";
import { api, json } from "@/lib/api";
import type { PredictionResult, Workload } from "@/lib/types";
import { ConfigurationComparison } from "@/components/configuration-comparison";
import { MetricCard } from "@/components/metric-card";
import { PageHeading, Panel, SourcePill } from "@/components/ui";

type Inputs = {
  current_cpu: number;
  ram: number;
  network: number;
  disk: number;
  incoming_requests: number;
  previous_cpu: number;
};

const initialInputs: Inputs = {
  current_cpu: 42, ram: 55, network: 38, disk: 36, incoming_requests: 1800, previous_cpu: 39,
};

function fromWorkload(workload: Workload): Inputs {
  return {
    current_cpu: workload.cpu,
    ram: workload.ram,
    network: workload.network,
    disk: workload.disk,
    incoming_requests: workload.incoming_requests,
    previous_cpu: workload.previous_cpu,
  };
}

export default function PredictionsPage({ workload }: { workload: Workload | null }) {
  const [values, setValues] = useState<Inputs>(workload ? fromWorkload(workload) : initialInputs);
  const [result, setResult] = useState<PredictionResult | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (workload && !result) setValues(fromWorkload(workload));
  }, [workload, result]);

  function update(key: keyof Inputs, value: string) {
    const number = Number(value);
    if (Number.isFinite(number)) setValues((current) => ({ ...current, [key]: key === "incoming_requests" ? Math.round(number) : number }));
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      setResult(await api<PredictionResult>("/predictions", json(values)));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The prediction could not be calculated.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageHeading eyebrow="Workspace / predictions" title="Ask what happens next." description="Submit your own workload to the persisted scikit-learn Random Forest. Inputs affect the result; nothing is retrained in the browser." action={<SourcePill tone="indigo"><BrainCircuit size={12} /> SAVED RANDOM FOREST</SourcePill>} />
      <div className="grid grid-2">
        <Panel title="Workload scenario" description="Set the six features used by the original training pipeline">
          <form onSubmit={submit}>
            <div className="form-grid">
              {([
                ["current_cpu", "Current CPU", 0, 100, 0.1, "%"],
                ["ram", "RAM utilization", 0, 100, 0.1, "%"],
                ["network", "Network utilization", 0, 100, 0.1, "%"],
                ["disk", "Disk utilization", 0, 100, 0.1, "%"],
                ["incoming_requests", "Incoming requests", 0, 1_000_000, 1, "requests"],
                ["previous_cpu", "Previous CPU", 0, 100, 0.1, "%"],
              ] as const).map(([key, label, min, max, step, unit]) => (
                <div className="field" key={key}>
                  <label htmlFor={`prediction-${key}`}>{label} <span className="muted">({unit})</span></label>
                  <input id={`prediction-${key}`} className="input mono" type="number" min={min} max={max} step={step} value={values[key]} onChange={(event) => update(key, event.target.value)} required />
                </div>
              ))}
            </div>
            <div className="note" style={{ margin: "15px 0" }}><Gauge size={14} />This is a generated cloud-workload scenario, separate from your computer’s live host readings.</div>
            <button type="submit" className="button button-primary" disabled={loading}><Play size={13} />{loading ? "Running saved model…" : "Predict future performance"}<ArrowRight size={13} /></button>
          </form>
          {error && <div className="error-box section-space" role="alert">{error}</div>}
        </Panel>

        <div className="grid" style={{ alignContent: "start" }}>
          {result ? (
            <>
              <div className="grid grid-2">
                <MetricCard label="Predicted next CPU" value={`${result.predicted_cpu.toFixed(1)}%`} caption={result.source} icon="prediction" tone={result.risk_level === "High" ? "rose" : "indigo"} />
                <MetricCard label="Performance risk" value={result.risk_level} caption={result.performance_status} icon="activity" tone={result.risk_level === "High" ? "rose" : result.risk_level === "Medium" ? "amber" : "green"} />
              </div>
              <ConfigurationComparison recommendation={result.configuration} title="Recommended capacity" />
              <Panel title="Resource estimate" description="Illustrative configuration derived from the forecast">
                <div className="grid grid-3">
                  <MetricCard label="Suggested CPU" value={`${result.configuration.suggested.vcpu} vCPU`} caption="per simulated replica" icon="cpu" />
                  <MetricCard label="Suggested RAM" value={`${result.configuration.suggested.ram_gb} GB`} caption="per simulated replica" icon="memory" />
                  <MetricCard label="Replicas" value={String(result.configuration.suggested.replicas)} caption="horizontal capacity" icon="requests" />
                </div>
                <div className="note" style={{ marginTop: 13 }}><ShieldCheck size={14} />Estimated monthly cost: ${result.costs.recommended_monthly?.toFixed(2)} · simulated, not billing data.</div>
              </Panel>
            </>
          ) : (
            <Panel title="Forecast output" description="The prediction and recommendation will appear here">
              <div className="empty-state" style={{ padding: "45px 18px" }}><BrainCircuit size={27} color="var(--accent)" /><p style={{ margin: "12px 0 0" }}>Adjust the workload values, then run the saved model.</p></div>
              <div className="note"><ShieldCheck size={14} />The Python Random Forest artifact is loaded by the API. No JavaScript model is substituted.</div>
            </Panel>
          )}
        </div>
      </div>
      <p className="footer-note">The predicted target is next-interval CPU utilization. Model training used 6,000 generated records. Predictions describe that synthetic workload domain and are not a forecast of the host running this UI.</p>
    </>
  );
}
