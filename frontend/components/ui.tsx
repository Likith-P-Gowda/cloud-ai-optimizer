"use client";

import type { ReactNode } from "react";

export function PageHeading({ eyebrow, title, description, action }: {
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <header className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p className="page-subtitle">{description}</p>
      </div>
      {action}
    </header>
  );
}

export function SectionHeading({ title, description, action }: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="section-heading">
      <div>
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function Panel({ title, description, action, children, className = "" }: {
  title?: string;
  description?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`surface panel ${className}`}>
      {(title || action) && (
        <div className="panel-title">
          <div>{title && <h3>{title}</h3>}{description && <p>{description}</p>}</div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function SourcePill({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "green" | "amber" | "indigo" | "rose" }) {
  return <span className={`tag ${tone === "green" ? "tag-green" : tone === "amber" ? "tag-amber" : tone === "indigo" ? "tag-indigo" : tone === "rose" ? "tag-rose" : "tag-neutral"}`}>{children}</span>;
}

export function LoadingPanel({ message = "Connecting to local services…" }: { message?: string }) {
  return (
    <div className="surface panel" role="status" style={{ minHeight: 118 }}>
      <div className="metric-caption"><span className="health-dot" />{message}</div>
      <div className="meter" style={{ marginTop: 16 }}><span style={{ width: "38%" }} /></div>
    </div>
  );
}
