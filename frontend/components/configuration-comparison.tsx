"use client";

import type { Recommendation } from "@/lib/types";
import { Panel, SourcePill } from "@/components/ui";

export function ConfigurationComparison({ recommendation, title = "Current → suggested capacity" }: {
  recommendation: Recommendation;
  title?: string;
}) {
  const rows = [
    { label: "vCPU per replica", current: recommendation.current.vcpu, suggested: recommendation.suggested.vcpu, unit: "vCPU" },
    { label: "RAM per replica", current: recommendation.current.ram_gb, suggested: recommendation.suggested.ram_gb, unit: "GB" },
    { label: "Replica count", current: recommendation.current.replicas, suggested: recommendation.suggested.replicas, unit: "replicas" },
  ];
  return (
    <Panel title={title} description="Rule-based sizing guidance only · no cloud changes are applied" action={<SourcePill tone="amber">SIMULATED</SourcePill>}>
      <div className="grid" style={{ gap: 18 }}>
        {rows.map((row) => {
          const max = Math.max(row.current, row.suggested, 1);
          return (
            <div key={row.label}>
              <div className="metric-top"><span>{row.label}</span><span className="mono">{row.current} {row.unit} <span className="muted">→</span> <strong>{row.suggested} {row.unit}</strong></span></div>
              <div style={{ display: "grid", gap: 5, marginTop: 9 }}>
                <div className="meter"><span style={{ width: `${(row.current / max) * 100}%`, background: "#9b9bab" }} /></div>
                <div className="meter"><span style={{ width: `${(row.suggested / max) * 100}%` }} /></div>
              </div>
            </div>
          );
        })}
      </div>
      <div className="chart-legend">
        <span className="legend-item"><i className="legend-dot" style={{ background: "#9b9bab" }} />Current configuration</span>
        <span className="legend-item"><i className="legend-dot" style={{ background: "var(--accent)" }} />Suggested configuration</span>
      </div>
      <hr className="divider" />
      <div className="grid" style={{ gap: 9 }}>
        {recommendation.reasons.map((reason, index) => <div className="note" key={`${index}-${reason}`}>{reason}</div>)}
      </div>
    </Panel>
  );
}
