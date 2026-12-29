"use client";

import { BrainCircuit, ChartNoAxesCombined, CircleHelp, Target } from "lucide-react";
import type { PredictionPoint } from "@/lib/types";
import { TrendChart } from "@/components/charts";
import { MetricCard } from "@/components/metric-card";
import { PageHeading, Panel, SourcePill } from "@/components/ui";

type Performance = {
  metrics: { mae: number; rmse: number; r2: number; train_rows: number; test_rows: number; dataset_rows: number; n_estimators: number };
  history: PredictionPoint[];
  algorithm: string;
  model_artifact: string;
  source: string;
};

export default function PerformancePage({ performance }: { performance: Performance | null }) {
  if (!performance) return <div className="empty-state">Loading the saved model’s held-out evaluation results…</div>;
  const { metrics } = performance;
  const data = performance.history.map((item) => ({ ...item, window: `#${item.sample}` }));
  const last = performance.history[performance.history.length - 1];
  const resources = last ? [
    { resource: "CPU", value: last.current_cpu },
    { resource: "RAM", value: last.ram },
    { resource: "Network", value: last.network },
    { resource: "Disk", value: last.disk },
  ] : [];
  return (
    <>
      <PageHeading eyebrow="Workspace / model observability" title="Know the model behind the number." description="Metrics below come from the original held-out evaluation split. Sample charts use the generated workload dataset, not the computer’s live host readings." action={<SourcePill tone="indigo"><BrainCircuit size={12} /> {performance.algorithm}</SourcePill>} />
      <div className="grid grid-4">
        <MetricCard label="Mean absolute error" value={`${metrics.mae.toFixed(2)} pp`} caption="Average absolute CPU percentage-point error" icon="prediction" />
        <MetricCard label="Root mean squared error" value={`${metrics.rmse.toFixed(2)} pp`} caption="Penalizes larger misses more strongly" icon="activity" />
        <MetricCard label="R² score" value={metrics.r2.toFixed(3)} caption="Held-out fit relative to mean baseline" icon="gpu" tone="green" />
        <MetricCard label="Test records" value={metrics.test_rows.toLocaleString()} caption={`${metrics.train_rows.toLocaleString()} training · 80 / 20 split`} icon="requests" />
      </div>
      <div className="grid grid-2 section-space">
        <Panel title="Actual vs predicted CPU" description="Target and Random Forest output over the last synthetic sample rows" action={<SourcePill tone="amber">SIMULATED DATA</SourcePill>}>
          <TrendChart data={data} series={[{ key: "actual_cpu", label: "Actual future CPU", color: "#109aaf" }, { key: "predicted_cpu", label: "Predicted CPU", color: "#5746d8", area: true }]} xKey="window" />
        </Panel>
        <Panel title="Feature context" description="Input utilization distribution in the latest synthetic workload row">
          {resources.length ? <TrendChart data={resources} series={[{ key: "value", label: "Utilization", color: "#7365cf", area: true }]} xKey="resource" /> : <div className="empty-state">No workload evaluation rows are available.</div>}
        </Panel>
      </div>
      <div className="grid grid-2 section-space">
        <Panel title="Training record" description="The persisted Python model remains the source of all predictions">
          <div className="grid" style={{ gap: 12 }}>
            <Fact label="Algorithm" value="RandomForestRegressor" />
            <Fact label="Ensemble size" value={`${metrics.n_estimators} decision trees`} />
            <Fact label="Dataset" value={`${metrics.dataset_rows.toLocaleString()} generated workload records`} />
            <Fact label="Artifact" value={performance.model_artifact} mono />
            <Fact label="Target" value="Future CPU utilization (%)" />
          </div>
        </Panel>
        <Panel title="How to read the evaluation" description="Synthetic accuracy should not be mistaken for production validation">
          <div className="note"><Target size={14} />MAE and RMSE are measured in CPU percentage points on a held-out test set; lower is better. R² closer to 1 is generally stronger on this dataset.</div>
          <div className="note" style={{ marginTop: 10 }}><CircleHelp size={14} />Generated examples are not representative of a particular cloud deployment. Validate against real workload telemetry before using any operational decision system.</div>
        </Panel>
      </div>
      <p className="footer-note">Source: {performance.source}. Predictions are made in Python by the saved scikit-learn model; the frontend does not retrain or duplicate the algorithm.</p>
    </>
  );
}

function Fact({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return <div className="metric-top"><span>{label}</span><strong className={mono ? "mono" : ""}>{value}</strong></div>;
}
