"use client";

import { AlertTriangle, ArrowUpRight, BadgeCheck, Lightbulb, ShieldAlert } from "lucide-react";
import type { Insight } from "@/lib/types";
import { PageHeading, SourcePill } from "@/components/ui";

const SEVERITY = {
  high: { label: "Priority", icon: ShieldAlert, tone: "rose" as const },
  medium: { label: "Watch", icon: AlertTriangle, tone: "amber" as const },
  low: { label: "Informational", icon: BadgeCheck, tone: "green" as const },
};

export default function InsightsPage({ insights, refresh }: { insights: Insight[]; refresh: () => void }) {
  const sorted = [...insights].sort((a, b) => ["high", "medium", "low"].indexOf(a.severity) - ["high", "medium", "low"].indexOf(b.severity));
  return (
    <>
      <PageHeading eyebrow="Workspace / intelligence" title="Signals, with receipts." description="Rule-based observations grounded in measurements, model output, and documented estimates. This product does not claim to use an LLM." action={<button className="button" onClick={refresh}><Lightbulb size={14} /> Refresh observations</button>} />
      <div className="note"><Lightbulb size={14} /><span><strong>Transparent rules, not generated prose.</strong> Each observation identifies its data source and the evidence behind it. Real host readings and synthetic workload forecasts are labeled separately.</span></div>
      <div className="grid grid-2 section-space">
        {sorted.map((insight, index) => {
          const severity = SEVERITY[insight.severity];
          const Icon = severity.icon;
          const measured = insight.source.startsWith("REAL");
          return (
            <article className={`insight-card ${insight.severity}`} key={`${insight.metric}-${insight.title}-${index}`}>
              <div className="insight-top">
                <SourcePill tone={severity.tone}><Icon size={11} /> {severity.label}</SourcePill>
                <SourcePill tone={measured ? "green" : "amber"}>{measured ? "MEASURED" : insight.source.startsWith("SIMULATED") ? "SIMULATED" : "ESTIMATED"}</SourcePill>
              </div>
              <h3 style={{ marginTop: 13 }}>{insight.title}</h3>
              <p>{insight.explanation}</p>
              <div className="insight-evidence"><span>{insight.metric} · </span>{insight.evidence}</div>
              <div className="metric-caption"><ArrowUpRight size={12} color="var(--accent)" /><strong style={{ color: "var(--ink-soft)" }}>Suggested next step:</strong> {insight.action}</div>
            </article>
          );
        })}
      </div>
      {!sorted.length && <div className="empty-state section-space">No rule observations are available yet. Collect a local sample to start.</div>}
      <p className="footer-note">These are capacity heuristics, not operational diagnoses. Thresholds summarize current measurements; predictions describe synthetic workload samples and do not forecast the local computer.</p>
    </>
  );
}
