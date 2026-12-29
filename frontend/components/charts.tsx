"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export type ChartRow = Record<string, number | string | null | undefined>;
export type Series = { key: string; label: string; color: string; area?: boolean };

function ChartTooltip({ active, payload, label, unit = "%" }: {
  active?: boolean;
  payload?: { color?: string; name?: string; value?: number | string }[];
  label?: string | number;
  unit?: string;
  percent?: boolean;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="surface-flat" style={{ padding: "9px 11px", boxShadow: "var(--shadow)", fontSize: 10 }}>
      <div className="muted" style={{ marginBottom: 6 }}>{label}</div>
      {payload.map((point) => (
        <div key={point.name} style={{ display: "flex", gap: 12, justifyContent: "space-between", marginTop: 4 }}>
          <span style={{ color: point.color }}>{point.name}</span>
          <strong className="mono" style={{ color: "var(--ink)" }}>
            {typeof point.value === "number" ? `${unit === "$" ? "$" : ""}${point.value.toFixed(1)}${unit === "$" ? "" : unit}` : point.value}
          </strong>
        </div>
      ))}
    </div>
  );
}

export function TrendChart({
  data,
  series,
  xKey,
  height = 245,
  showYAxis = true,
  percent = true,
  unit = percent ? "%" : "",
}: {
  data: ChartRow[];
  series: Series[];
  xKey: string;
  height?: number;
  showYAxis?: boolean;
  percent?: boolean;
  unit?: string;
}) {
  if (!data.length) return <div className="empty-state" style={{ height }}>Collecting the first real samples…</div>;
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer>
        <AreaChart data={data} margin={{ top: 8, right: 7, left: showYAxis ? -17 : 0, bottom: 0 }}>
          <defs>
            {series.map((item) => (
              <linearGradient key={item.key} id={`fill-${item.key}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={item.color} stopOpacity={0.20} />
                <stop offset="92%" stopColor={item.color} stopOpacity={0.005} />
              </linearGradient>
            ))}
          </defs>
          <CartesianGrid vertical={false} stroke="var(--line)" strokeDasharray="3 5" />
          <XAxis dataKey={xKey} tickLine={false} axisLine={false} tick={{ fill: "var(--muted)", fontSize: 9 }} minTickGap={30} />
          {showYAxis && (
            <YAxis domain={percent ? [0, 100] : ["auto", "auto"]} tickLine={false} axisLine={false} tick={{ fill: "var(--muted)", fontSize: 9 }} tickFormatter={(value: number) => unit === "$" ? `$${value}` : `${value}${unit}`} />
          )}
          {series.length > 1 && <Legend align="right" verticalAlign="top" height={28} iconType="circle" wrapperStyle={{ fontSize: 9, color: "var(--ink-soft)" }} />}
          <Tooltip content={<ChartTooltip unit={unit} />} />
          {series.map((item) => item.area ? (
            <Area key={item.key} type="monotone" dataKey={item.key} name={item.label} stroke={item.color} strokeWidth={2} fill={`url(#fill-${item.key})`} activeDot={{ r: 4, strokeWidth: 0 }} connectNulls animationDuration={450} />
          ) : (
            <Line key={item.key} type="monotone" dataKey={item.key} name={item.label} stroke={item.color} strokeWidth={2} dot={false} activeDot={{ r: 4, strokeWidth: 0 }} connectNulls animationDuration={450} />
          ))}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function Sparkline({ values, color = "var(--accent)" }: { values: (number | null | undefined)[]; color?: string }) {
  const data = values
    .filter((value): value is number => typeof value === "number" && Number.isFinite(value))
    .map((value, index) => ({ index, value }));
  if (data.length < 2) return <div className="sparkline" aria-hidden="true" />;
  return (
    <div className="sparkline" aria-hidden="true">
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 3, right: 0, bottom: 0, left: 0 }}>
          <Line type="monotone" dataKey="value" stroke={color} strokeWidth={1.7} dot={false} activeDot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
