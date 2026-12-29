"use client";

import { Activity, Cpu, Database, Eye, Gauge, LockKeyhole, Server, Sparkles } from "lucide-react";
import { PageHeading, Panel, SourcePill } from "@/components/ui";

const cards = [
  { icon: Activity, title: "Local hardware", text: "CPU, memory, disk, and network samples come from psutil. NVIDIA utilization, temperature, and VRAM use nvidia-smi when available." },
  { icon: Cpu, title: "Random Forest", text: "The original saved scikit-learn model estimates next-interval CPU from six workload inputs. The Python artifact stays authoritative." },
  { icon: Database, title: "Synthetic workload", text: "Generated rows drive model evaluation, example requests, scaling guidance, and all illustrative cloud-cost comparisons." },
  { icon: Gauge, title: "Model capacity", text: "A curated local catalogue links to official Ollama pages. Memory fit is a context-aware estimate, not a measured benchmark." },
];

export default function AboutPage() {
  return (
    <>
      <PageHeading eyebrow="Workspace / about" title="A clear line between signal and simulation." description="CloudPulse AI is a local-first infrastructure intelligence prototype. It makes the source of each number part of the product." action={<SourcePill tone="green"><Eye size={12} /> SOURCE-LABELED</SourcePill>} />
      <div className="hero-card" style={{ minHeight: 225, gridTemplateColumns: "1fr .65fr" }}>
        <div className="hero-copy">
          <div className="eyebrow">Product principle</div>
          <h1 style={{ fontSize: 33 }}>Useful guidance.<br /><span>Honest evidence.</span></h1>
          <p>Real local telemetry and simulated cloud examples live side by side—but never under the same label.</p>
        </div>
        <div style={{ display: "grid", placeItems: "center", color: "var(--accent)" }} aria-hidden="true"><div className="scene-fallback-orbit" /></div>
      </div>
      <div className="grid grid-2 section-space">
        {cards.map(({ icon: Icon, title, text }) => <Panel key={title} title={title}><div className="metric-caption" style={{ lineHeight: 1.8 }}><Icon size={15} color="var(--accent)" />{text}</div></Panel>)}
      </div>
      <div className="grid grid-2 section-space">
        <Panel title="Architecture" description="Local services, explicit API boundaries, no JavaScript reimplementation of Python logic">
          <div className="grid" style={{ gap: 10 }}>
            <Architecture icon={<Server size={15} />} name="Next.js / React / TypeScript" note="Premium responsive client · localhost:3000" />
            <Architecture icon={<Activity size={15} />} name="FastAPI" note="Typed REST endpoints · localhost:8000" />
            <Architecture icon={<Cpu size={15} />} name="Python service layer" note="Existing scikit-learn, psutil, model-compatibility and cost modules" />
            <Architecture icon={<LockKeyhole size={15} />} name="Local-first integrations" note="Ollama localhost API and optional read-only AWS SDK credentials" />
          </div>
        </Panel>
        <Panel title="What this product does not claim">
          <div className="grid" style={{ gap: 10 }}>
            <div className="note"><Sparkles size={14} />AI Insights use visible rules. No LLM is integrated.</div>
            <div className="note">No real cloud telemetry appears unless you explicitly submit a CloudWatch query with a local AWS profile.</div>
            <div className="note">Configuration and cost pages are illustrative; recommendations are never applied to cloud infrastructure.</div>
            <div className="note">Compatibility classifications are memory heuristics, not speed or quality guarantees.</div>
          </div>
        </Panel>
      </div>
      <p className="footer-note">Built with Python, scikit-learn, FastAPI, Next.js, React, TypeScript, Recharts, Three.js, psutil, and Joblib.</p>
    </>
  );
}

function Architecture({ icon, name, note }: { icon: React.ReactNode; name: string; note: string }) {
  return <div className="metric-top"><span style={{ display: "flex", alignItems: "center", gap: 8, color: "var(--accent)" }}>{icon}<strong style={{ color: "var(--ink)" }}>{name}</strong></span><span className="muted">{note}</span></div>;
}
