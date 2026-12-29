"use client";

import { Activity, ArrowDown, ArrowUp, Cpu, Database, Gauge, HardDrive, MemoryStick, Network, Sparkles } from "lucide-react";
import { Sparkline } from "@/components/charts";

const ICONS = {
  activity: Activity,
  cpu: Cpu,
  disk: HardDrive,
  gpu: Gauge,
  memory: MemoryStick,
  network: Network,
  prediction: Sparkles,
  requests: Database,
} as const;

export function MetricCard({
  label,
  value,
  caption,
  icon,
  values = [],
  color,
  tone,
  badge,
}: {
  label: string;
  value: string;
  caption: string;
  icon: keyof typeof ICONS;
  values?: (number | null | undefined)[];
  color?: string;
  tone?: "green" | "amber" | "rose" | "indigo";
  badge?: string;
}) {
  const Icon = ICONS[icon];
  const tagClass = tone === "green" ? "tag-green" : tone === "amber" ? "tag-amber" : tone === "rose" ? "tag-rose" : "tag-indigo";
  return (
    <article className="metric-card">
      <div className="metric-top">
        <span>{label}</span>
        {badge ? <span className={`tag ${tagClass}`} style={{ padding: "4px 7px" }}>{badge}</span> : <span className="metric-icon"><Icon size={14} /></span>}
      </div>
      <div className="metric-value">{value}</div>
      <div className="metric-caption">{caption}</div>
      <Sparkline values={values} color={color} />
    </article>
  );
}

export function TrendPill({ value, label }: { value: number; label: string }) {
  const Increasing = value >= 0 ? ArrowUp : ArrowDown;
  return <span className="tag tag-neutral"><Increasing size={11} />{Math.abs(value).toFixed(1)}% {label}</span>;
}
