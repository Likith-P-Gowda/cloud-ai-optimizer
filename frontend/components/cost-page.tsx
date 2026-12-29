"use client";

import { useMemo, useState } from "react";
import { CircleDollarSign, Info, PiggyBank, TrendingDown } from "lucide-react";
import type { Costs } from "@/lib/types";
import { TrendChart } from "@/components/charts";
import { MetricCard } from "@/components/metric-card";
import { PageHeading, Panel, SourcePill } from "@/components/ui";

export default function CostPage({ costs }: { costs: Costs | null }) {
  const [windowSize, setWindowSize] = useState(24);
  const history = useMemo(() => (costs?.history ?? []).slice(-windowSize).map((row) => ({ ...row, sample_label: `#${row.sample}` })), [costs, windowSize]);
  if (!costs) return <div className="empty-state">Cost analytics are loading from the workload dataset.</div>;
  const optimized = costs.optimized_monthly ?? costs.recommended_monthly ?? 0;
  return (
    <>
      <PageHeading eyebrow="Workspace / cost intelligence" title="Capacity has a cost curve." description="Illustrative monthly infrastructure cost estimates derived from generated cloud workloads—not AWS, Azure, or other billing data." action={<SourcePill tone="amber">SIMULATED ESTIMATE</SourcePill>} />
      <div className="note"><Info size={14} /><span><strong>No billing integration is configured.</strong> These values use the project’s fixed demo rates: {costs.rates} They are comparisons, not a financial forecast.</span></div>
      <div className="grid grid-4 section-space">
        <MetricCard label="Current monthly estimate" value={`$${costs.current_monthly.toFixed(2)}`} caption="Existing simulated configuration" icon="requests" color="#77738b" values={costs.history?.map((row) => row.current_monthly)} badge="DEMO" />
        <MetricCard label="Optimized estimate" value={`$${optimized.toFixed(2)}`} caption="Rule-based recommended shape" icon="prediction" color="#5746d8" values={costs.history?.map((row) => row.optimized_monthly)} badge="DEMO" />
        <MetricCard label="Potential difference" value={`$${costs.potential_savings.toFixed(2)}`} caption={costs.potential_savings > 0 ? "Per simulated month, if guidance were applied" : "No simulated savings in the latest sample"} icon="activity" tone={costs.potential_savings > 0 ? "green" : "indigo"} />
        <MetricCard label="Utilization efficiency" value={`${costs.efficiency.toFixed(1)}%`} caption="Heuristic score from CPU, RAM, network and disk" icon="memory" color="#168a76" />
      </div>
      <div className="grid grid-2 section-space">
        <Panel title="Cost scenario curve" description="Each point is a workload row; it is not a date or real invoice" action={<select className="select" aria-label="Cost scenario range" value={windowSize} onChange={(event) => setWindowSize(Number(event.target.value))} style={{ width: 120 }}><option value={12}>12 samples</option><option value={24}>24 samples</option><option value={36}>36 samples</option></select>}>
          <TrendChart data={history} series={[{ key: "current_monthly", label: "Current monthly estimate", color: "#9997aa", area: true }, { key: "optimized_monthly", label: "Optimized estimate", color: "#5746d8" }]} xKey="sample_label" percent={false} unit="$" />
        </Panel>
        <Panel title="Resource efficiency lens" description="The app estimates fixed monthly cost per replica from vCPU and RAM">
          <div className="grid" style={{ gap: 17 }}>
            <div><div className="metric-top"><span>Fixed demo rate</span><strong className="mono">$18 / vCPU + $5 / GB RAM</strong></div><p className="metric-caption" style={{ marginTop: 5 }}>Illustrative monthly rate · multiplied by simulated replicas</p></div>
            <div><div className="metric-top"><span>Cost history samples</span><strong className="mono">{history.length}</strong></div><div className="meter" style={{ marginTop: 8 }}><span style={{ width: `${Math.min(100, history.length / 36 * 100)}%` }} /></div></div>
            <div className="note"><PiggyBank size={15} />Potential savings are clipped at zero: the demo does not represent a cost increase as a “saving.”</div>
            <div className="note"><TrendingDown size={15} />No billing API is called. No real cloud account, invoice, or discount is inferred.</div>
          </div>
        </Panel>
      </div>
      <p className="footer-note">The workload dataset has no calendar timestamps; chart points are ordinal synthetic samples and should not be read as daily or monthly actuals.</p>
    </>
  );
}
