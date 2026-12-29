"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  Activity, ArrowLeftRight, BrainCircuit, ChevronLeft, ChevronRight, CircleDollarSign,
  Cpu, Database, Gauge, Info, LayoutDashboard, Lightbulb, Menu, Moon, Network,
  Orbit, Server, Settings2, Shield, Sun, WandSparkles, type LucideIcon,
} from "lucide-react";
import { memo, useCallback, useEffect, useState } from "react";
import AboutPage from "@/components/about-page";
import CompatibilityPage from "@/components/compatibility-page";
import CostPage from "@/components/cost-page";
import InsightsPage from "@/components/insights-page";
import MonitoringPage from "@/components/monitoring-page";
import { api } from "@/lib/api";
import type { Costs, Hardware, Insight, Monitoring, Overview, PredictionPoint } from "@/lib/types";
import OverviewPage from "@/components/overview-page";
import OptimizerPage from "@/components/optimizer-page";
import PerformancePage from "@/components/performance-page";
import PredictionsPage from "@/components/predictions-page";
import { LoadingPanel } from "@/components/ui";

type PageName =
  | "Overview"
  | "Live Monitoring"
  | "AI Predictions"
  | "AI Insights"
  | "Configuration Optimizer"
  | "AI Model Compatibility"
  | "Cost Intelligence"
  | "Model Performance"
  | "About";

type Performance = {
  metrics: { mae: number; rmse: number; r2: number; train_rows: number; test_rows: number; dataset_rows: number; n_estimators: number };
  history: PredictionPoint[];
  algorithm: string;
  model_artifact: string;
  source: string;
};

const NAV: { label: PageName; icon: LucideIcon; group: "Observe" | "Optimize" | "Explore" }[] = [
  { label: "Overview", icon: LayoutDashboard, group: "Observe" },
  { label: "Live Monitoring", icon: Activity, group: "Observe" },
  { label: "AI Predictions", icon: BrainCircuit, group: "Observe" },
  { label: "AI Insights", icon: Lightbulb, group: "Observe" },
  { label: "Configuration Optimizer", icon: Settings2, group: "Optimize" },
  { label: "AI Model Compatibility", icon: Cpu, group: "Optimize" },
  { label: "Cost Intelligence", icon: CircleDollarSign, group: "Optimize" },
  { label: "Model Performance", icon: Gauge, group: "Explore" },
  { label: "About", icon: Info, group: "Explore" },
];

type PageViewProps = {
  page: PageName;
  overview: Overview | null;
  monitoring: Monitoring | null;
  performance: Performance | null;
  costs: Costs | null;
  insights: Insight[];
  navigate: (page: string) => void;
  refreshMonitoring: () => void;
  refreshInsights: () => void;
  detectHardware: () => Promise<Hardware>;
};

const PageView = memo(function PageView(props: PageViewProps) {
  const {
    page, overview, monitoring, performance, costs, insights,
    navigate, refreshMonitoring, refreshInsights, detectHardware,
  } = props;
  if (page === "Overview") return <OverviewPage overview={overview} monitoring={monitoring} performance={performance?.history ?? []} insights={insights} navigate={navigate} />;
  if (page === "Live Monitoring") return <MonitoringPage monitoring={monitoring} refresh={refreshMonitoring} />;
  if (page === "AI Predictions") return <PredictionsPage workload={overview?.workload ?? null} />;
  if (page === "AI Insights") return <InsightsPage insights={insights} refresh={refreshInsights} />;
  if (page === "Configuration Optimizer") return <OptimizerPage overview={overview} />;
  if (page === "AI Model Compatibility") return <CompatibilityPage hardware={overview?.hardware ?? null} detectHardware={detectHardware} />;
  if (page === "Cost Intelligence") return <CostPage costs={costs} />;
  if (page === "Model Performance") return <PerformancePage performance={performance} />;
  return <AboutPage />;
}, (previous, next) => {
  if (previous.page !== next.page) return false;
  if (previous.navigate !== next.navigate) return false;
  switch (next.page) {
    case "Overview":
      return previous.overview === next.overview
        && previous.monitoring === next.monitoring
        && previous.performance === next.performance
        && previous.insights === next.insights;
    case "Live Monitoring":
      return previous.monitoring === next.monitoring
        && previous.refreshMonitoring === next.refreshMonitoring;
    case "AI Predictions":
    case "Configuration Optimizer":
      return previous.overview === next.overview;
    case "AI Insights":
      return previous.insights === next.insights
        && previous.refreshInsights === next.refreshInsights;
    case "AI Model Compatibility":
      return previous.overview?.hardware === next.overview?.hardware
        && previous.detectHardware === next.detectHardware;
    case "Cost Intelligence":
      return previous.costs === next.costs;
    case "Model Performance":
      return previous.performance === next.performance;
    case "About":
      return true;
  }
});

export default function Dashboard() {
  const [page, setPage] = useState<PageName>("Overview");
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [monitoring, setMonitoring] = useState<Monitoring | null>(null);
  const [performance, setPerformance] = useState<Performance | null>(null);
  const [costs, setCosts] = useState<Costs | null>(null);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [apiError, setApiError] = useState("");
  const [apiOnline, setApiOnline] = useState(false);
  const [lastSample, setLastSample] = useState("");

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("cloudpulse-theme");
      if (saved === "dark" || saved === "light") setTheme(saved);
    } catch { /* Theme persistence is optional. */ }
    let active = true;
    async function initialLoad() {
      const results = await Promise.allSettled([
        api<Overview>("/overview"),
        api<Monitoring>("/monitoring"),
        api<Performance>("/performance"),
        api<Costs>("/costs"),
        api<{ insights: Insight[] }>("/insights"),
      ]);
      if (!active) return;
      const [overviewResult, monitoringResult, performanceResult, costsResult, insightResult] = results;
      if (overviewResult.status === "fulfilled") setOverview(overviewResult.value);
      if (monitoringResult.status === "fulfilled") { setMonitoring(monitoringResult.value); setLastSample(monitoringResult.value.sample.timestamp); }
      if (performanceResult.status === "fulfilled") setPerformance(performanceResult.value);
      if (costsResult.status === "fulfilled") setCosts(costsResult.value);
      if (insightResult.status === "fulfilled") setInsights(insightResult.value.insights);
      const failed = results.find((result) => result.status === "rejected");
      if (failed?.status === "rejected") setApiError(failed.reason instanceof Error ? failed.reason.message : "One or more API services did not respond.");
      else { setApiOnline(true); setApiError(""); }
    }
    void initialLoad();
    return () => { active = false; };
  }, []);

  const sampleHardware = useCallback(async () => {
    try {
      const result = await api<Monitoring>("/monitoring");
      setMonitoring(result);
      setLastSample(result.sample.timestamp);
      setApiOnline(true);
      setApiError("");
    } catch (reason) {
      setApiOnline(false);
      setApiError(reason instanceof Error ? reason.message : "Hardware sampling failed.");
    }
  }, []);

  useEffect(() => {
    let active = true;
    let timeout: number | undefined;
    const poll = async () => {
      try {
        const result = await api<Monitoring>("/monitoring");
        if (active) {
          setMonitoring(result);
          setLastSample(result.sample.timestamp);
          setApiOnline(true);
          setApiError("");
        }
      } catch (reason) {
        if (active) {
          setApiOnline(false);
          setApiError(reason instanceof Error ? reason.message : "Hardware sampling failed.");
        }
      } finally {
        if (active) timeout = window.setTimeout(poll, 3000);
      }
    };
    timeout = window.setTimeout(poll, 3000);
    return () => { active = false; if (timeout) window.clearTimeout(timeout); };
  }, []);

  const refreshInsights = useCallback(async () => {
    try {
      const response = await api<{ insights: Insight[] }>("/insights");
      setInsights(response.insights);
    } catch (reason) {
      setApiError(reason instanceof Error ? reason.message : "Could not refresh insights.");
    }
  }, []);

  useEffect(() => {
    let active = true;
    let timeout: number | undefined;
    const poll = async () => {
      try {
        const response = await api<{ insights: Insight[] }>("/insights");
        if (active) setInsights(response.insights);
      } catch (reason) {
        if (active) setApiError(reason instanceof Error ? reason.message : "Could not refresh insights.");
      } finally {
        if (active) timeout = window.setTimeout(poll, 15_000);
      }
    };
    timeout = window.setTimeout(poll, 15_000);
    return () => { active = false; if (timeout) window.clearTimeout(timeout); };
  }, []);

  const choosePage = useCallback((target: string) => {
    setPage(target as PageName);
    setMobileOpen(false);
  }, []);

  function toggleTheme() {
    const next = theme === "light" ? "dark" : "light";
    setTheme(next);
    try { window.localStorage.setItem("cloudpulse-theme", next); } catch { /* Theme persistence is optional. */ }
  }

  const detectHardware = useCallback(async (): Promise<Hardware> => {
    const result = await api<Hardware>("/hardware");
    setOverview((current) => current ? { ...current, hardware: result } : current);
    return result;
  }, []);
  const refreshMonitoring = useCallback(() => { void sampleHardware(); }, [sampleHardware]);
  const refreshInsightsClick = useCallback(() => { void refreshInsights(); }, [refreshInsights]);

  return (
    <div className={`app-shell theme-${theme}`}>
      {mobileOpen && <button className="nav-backdrop" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
      <aside className={`sidebar ${collapsed ? "is-collapsed" : ""} ${mobileOpen ? "mobile-open" : ""}`} aria-label="Primary navigation">
        <div className="brand">
          <div className="brand-mark"><Orbit size={19} /></div>
          <div className="brand-copy"><div className="brand-name">CloudPulse AI</div><div className="brand-caption">Infrastructure intelligence</div></div>
        </div>
        {(["Observe", "Optimize", "Explore"] as const).map((group) => (
          <div key={group} style={{ marginBottom: 19 }}>
            {!collapsed && <div className="nav-label">{group}</div>}
            <nav className="nav-list" aria-label={`${group} pages`}>
              {NAV.filter((item) => item.group === group).map(({ label, icon: Icon }) => (
                <button key={label} className={`nav-item ${page === label ? "active" : ""}`} aria-current={page === label ? "page" : undefined} title={collapsed ? label : undefined} onClick={() => choosePage(label)}>
                  <Icon size={16} /><span>{label}</span>
                </button>
              ))}
            </nav>
          </div>
        ))}
        <div className="sidebar-bottom">
          {!collapsed && <div className="workspace-card"><div className="workspace-card-top"><span className="health-dot" />Local workspace</div><p>Real host metrics · synthetic cloud scenarios</p></div>}
          <div className="side-footer"><Shield size={14} /><span className="sidebar-foot-copy">Private by default · localhost</span></div>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" aria-label="Open navigation" onClick={() => setMobileOpen((value) => !value)}><Menu size={16} /></button>
            <button className="icon-button collapse-button" aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"} onClick={() => setCollapsed((value) => !value)}><span className="desktop-collapse">{collapsed ? <ChevronRight size={15} /> : <ChevronLeft size={15} />}</span><span className="mobile-collapse"><ArrowLeftRight size={15} /></span></button>
            <div className="breadcrumb"><span>CloudPulse</span><span style={{ margin: "0 8px", color: "var(--line-strong)" }}>/</span><strong>{page}</strong></div>
          </div>
          <div className="topbar-actions">
            <div className="top-status"><span className="health-dot" style={{ background: apiOnline ? "var(--mint)" : "var(--amber)" }} /><span className="status-copy">{apiOnline ? `Local API connected${lastSample ? ` · sampled ${new Date(lastSample).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : ""}` : "Connecting to local API"}</span></div>
            <button className="icon-button" aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`} title="Toggle theme" onClick={toggleTheme}>{theme === "light" ? <Moon size={15} /> : <Sun size={15} />}</button>
          </div>
        </header>
        <main className="page-container">
          {apiError && <div className="error-box" role="status" style={{ marginBottom: 15 }}><Server size={15} />{apiError}</div>}
          {!overview && !apiError && <LoadingPanel />}
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={page} className="page-enter" initial={{ opacity: 0, y: 7 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -4 }} transition={{ duration: 0.18, ease: "easeOut" }}>
              <PageView
                page={page}
                overview={overview}
                monitoring={monitoring}
                performance={performance}
                costs={costs}
                insights={insights}
                navigate={choosePage}
                refreshMonitoring={refreshMonitoring}
                refreshInsights={refreshInsightsClick}
                detectHardware={detectHardware}
              />
            </motion.div>
          </AnimatePresence>
          <div className="footer-note" style={{ display: "flex", justifyContent: "space-between", gap: 12, borderTop: "1px solid var(--line)", paddingTop: 16 }}>
            <span>CloudPulse AI <span className="mono">·</span> local-first infrastructure intelligence</span>
            <span>Real host telemetry is separate from simulated workload examples.</span>
          </div>
        </main>
      </div>
    </div>
  );
}
