"use client";

import { useEffect, useMemo, useState } from "react";
import { Check, CheckCircle2, ChevronDown, Copy, Cpu, Download, ExternalLink, Gamepad2, HardDrive, MemoryStick, RefreshCw, Search, Server, Sparkles, WandSparkles } from "lucide-react";
import { api, json } from "@/lib/api";
import type { Hardware, HardwareProfile, LocalModel } from "@/lib/types";
import { PageHeading, Panel, SourcePill } from "@/components/ui";

const CATEGORIES = ["Chat", "Coding", "Reasoning", "Mathematics", "Small language models"];
const CONTEXTS = [2048, 4096, 8192, 16384, 32768];
const FIT_STYLE: Record<string, "green" | "indigo" | "amber" | "rose"> = {
  "Excellent Fit": "green",
  "Good Fit": "indigo",
  "Possible with CPU Offloading": "amber",
  "Not Recommended": "rose",
};

type RecommendationResponse = {
  models: LocalModel[];
  hardware: HardwareProfile;
  upgrade_suggestions: string[];
  catalogue_source: string;
  catalogue_size: number;
};

type OllamaStatus = { available: boolean; message: string; models: { name: string; size_gb: number; modified_at: string }[] };

function profileFromHardware(value?: Hardware | null): HardwareProfile {
  return {
    source: value?.source ?? "MANUAL user-provided hardware profile",
    cpu_name: value?.cpu_name ?? "Manual CPU configuration",
    cpu_cores: value?.cpu_cores ?? 8,
    cpu_threads: value?.cpu_threads ?? 16,
    total_ram_gb: value?.total_ram_gb ?? 16,
    available_ram_gb: value?.available_ram_gb ?? 8,
    total_storage_gb: value?.total_storage_gb ?? 500,
    available_storage_gb: value?.available_storage_gb ?? 100,
    operating_system: value?.operating_system ?? "Not specified",
    gpu_name: value?.gpu_name ?? null,
    gpu_total_vram_gb: value?.gpu_total_vram_gb ?? null,
    gpu_free_vram_gb: value?.gpu_free_vram_gb ?? null,
    gpu_used_vram_gb: value?.gpu_used_vram_gb ?? null,
    gpu_utilization_percent: value?.gpu_utilization_percent ?? null,
  };
}

export default function CompatibilityPage({
  hardware,
  detectHardware,
}: {
  hardware: Hardware | null;
  detectHardware: () => Promise<Hardware>;
}) {
  const [profile, setProfile] = useState<HardwareProfile>(() => profileFromHardware(hardware));
  const [response, setResponse] = useState<RecommendationResponse | null>(null);
  const [categories, setCategories] = useState<string[]>([]);
  const [search, setSearch] = useState("");
  const [maxParameters, setMaxParameters] = useState(8);
  const [context, setContext] = useState(8192);
  const [sort, setSort] = useState("compatibility");
  const [gpuOnly, setGpuOnly] = useState(false);
  const [cpuOnly, setCpuOnly] = useState(false);
  const [manualOpen, setManualOpen] = useState(!hardware);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const [ollama, setOllama] = useState<OllamaStatus | null>(null);
  const [ollamaBusy, setOllamaBusy] = useState(false);
  const [copied, setCopied] = useState("");

  async function loadRecommendations(nextProfile = profile) {
    setError("");
    setLoading(true);
    try {
      const result = await api<RecommendationResponse>("/models/recommend", json({
        hardware: nextProfile,
        categories,
        search,
        maximum_parameters_b: maxParameters,
        context_tokens: context,
        gpu_friendly_only: gpuOnly,
        cpu_friendly_only: cpuOnly,
        sort,
      }));
      setResponse(result);
      setSelected((previous) => previous.filter((name) => result.models.some((model) => model.name === name)));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The model compatibility analysis failed.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!hardware) return;
    const next = profileFromHardware(hardware);
    setProfile(next);
    void loadRecommendations(next);
    // Load the detected profile once; filter changes are applied explicitly.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hardware]);

  async function autoDetect() {
    setError("");
    setLoading(true);
    try {
      const next = profileFromHardware(await detectHardware());
      setProfile(next);
      setManualOpen(false);
      await loadRecommendations(next);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Hardware auto-detection failed.");
      setManualOpen(true);
      setLoading(false);
    }
  }

  async function inspectOllama() {
    setOllamaBusy(true);
    try {
      setOllama(await api<OllamaStatus>("/ollama"));
    } catch (reason) {
      setOllama({ available: false, models: [], message: reason instanceof Error ? reason.message : "The local Ollama API could not be reached." });
    } finally {
      setOllamaBusy(false);
    }
  }

  function updateProfile<K extends keyof HardwareProfile>(key: K, value: HardwareProfile[K]) {
    setProfile((current) => ({ ...current, [key]: value, source: "MANUAL user-provided hardware profile" }));
  }

  const compared = useMemo(() => (response?.models ?? []).filter((model) => selected.includes(model.name)), [response, selected]);
  const installed = new Set((ollama?.models ?? []).map((model) => model.name));

  return (
    <>
      <PageHeading eyebrow="Workspace / local AI" title="Find the models your machine can hold." description="Compare sourced local model tags with available RAM, free VRAM, context, runtime reserve, and storage. Recommendations are estimates, not speed guarantees." action={<button className="button button-primary" onClick={autoDetect} disabled={loading}><WandSparkles size={14} />{loading ? "Detecting…" : "Auto-detect hardware"}</button>} />

      {response && (
        <div className="grid grid-4">
          <HardwareTile icon={<Cpu size={15} />} label="Processor" value={profile.cpu_name} detail={`${profile.cpu_cores} cores · ${profile.cpu_threads} threads`} />
          <HardwareTile icon={<MemoryStick size={15} />} label="System RAM" value={`${profile.available_ram_gb.toFixed(1)} GB free`} detail={`${profile.total_ram_gb.toFixed(1)} GB total`} />
          <HardwareTile icon={<Gamepad2 size={15} />} label="GPU / VRAM" value={profile.gpu_name ?? "No GPU reported"} detail={profile.gpu_free_vram_gb === null ? "CPU inference may still be possible" : `${profile.gpu_free_vram_gb.toFixed(2)} GB free · ${profile.gpu_total_vram_gb?.toFixed(2)} GB total`} />
          <HardwareTile icon={<HardDrive size={15} />} label="Storage" value={`${profile.available_storage_gb.toFixed(1)} GB free`} detail={`${profile.total_storage_gb.toFixed(1)} GB total · ${profile.operating_system}`} />
        </div>
      )}
      {response && <div className="note section-space"><CheckCircle2 size={14} /><span><strong>{profile.source}</strong> · {profile.gpu_utilization_percent === null || profile.gpu_utilization_percent === undefined ? "GPU utilization unavailable" : `GPU ${profile.gpu_utilization_percent.toFixed(0)}% · ${profile.gpu_used_vram_gb?.toFixed(2) ?? "—"} GB used`} · catalogue contains {response.catalogue_size} curated entries.</span></div>}
      {error && <div className="error-box section-space" role="alert">{error}</div>}

      <details className="surface-flat panel section-space" open={manualOpen} onToggle={(event) => setManualOpen((event.currentTarget as HTMLDetailsElement).open)}>
        <summary style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, cursor: "pointer", listStyle: "none", fontWeight: 700 }}>
          <span style={{ display: "flex", alignItems: "center", gap: 8 }}><SlidersIcon /> Configure hardware manually</span><ChevronDown size={14} />
        </summary>
        <p className="metric-caption" style={{ margin: "9px 0 15px" }}>Entries are user-provided. Use this when automatic detection is unavailable or to compare another computer.</p>
        <div className="form-grid">
          <InputField label="CPU name" value={profile.cpu_name} onChange={(value) => updateProfile("cpu_name", value)} />
          <InputField label="Physical CPU cores" value={profile.cpu_cores} type="number" min={1} onChange={(value) => updateProfile("cpu_cores", Number(value))} />
          <InputField label="Logical CPU threads" value={profile.cpu_threads} type="number" min={1} onChange={(value) => updateProfile("cpu_threads", Number(value))} />
          <InputField label="Operating system" value={profile.operating_system} onChange={(value) => updateProfile("operating_system", value)} />
          <InputField label="Total system RAM (GB)" value={profile.total_ram_gb} type="number" min={1} step={0.1} onChange={(value) => updateProfile("total_ram_gb", Number(value))} />
          <InputField label="Available system RAM (GB)" value={profile.available_ram_gb} type="number" min={0} step={0.1} onChange={(value) => updateProfile("available_ram_gb", Number(value))} />
          <InputField label="Total disk storage (GB)" value={profile.total_storage_gb} type="number" min={1} step={1} onChange={(value) => updateProfile("total_storage_gb", Number(value))} />
          <InputField label="Available disk storage (GB)" value={profile.available_storage_gb} type="number" min={0} step={1} onChange={(value) => updateProfile("available_storage_gb", Number(value))} />
          <InputField label="GPU / accelerator name (optional)" value={profile.gpu_name ?? ""} onChange={(value) => updateProfile("gpu_name", value || null)} />
          <InputField label="Total dedicated VRAM (GB)" value={profile.gpu_total_vram_gb ?? ""} type="number" min={0} step={0.1} onChange={(value) => updateProfile("gpu_total_vram_gb", value === "" ? null : Number(value))} />
          <InputField label="Available VRAM (GB)" value={profile.gpu_free_vram_gb ?? ""} type="number" min={0} step={0.1} onChange={(value) => updateProfile("gpu_free_vram_gb", value === "" ? null : Number(value))} />
          <InputField label="GPU utilization (%)" value={profile.gpu_utilization_percent ?? ""} type="number" min={0} max={100} onChange={(value) => updateProfile("gpu_utilization_percent", value === "" ? null : Number(value))} />
        </div>
        <button className="button" style={{ marginTop: 13 }} onClick={() => { setProfile((current) => ({ ...current, source: "MANUAL user-provided hardware profile" })); void loadRecommendations({ ...profile, source: "MANUAL user-provided hardware profile" }); }} disabled={loading}>
          <Check size={13} />Use this hardware profile
        </button>
      </details>

      <Panel title="Find compatible models" description="Every filter changes the recommendations returned from the existing Python compatibility engine" className="section-space">
        <div className="form-grid">
          <div className="field"><label htmlFor="model-search">Search name or family</label><div style={{ position: "relative" }}><Search size={14} style={{ position: "absolute", left: 10, top: 12, color: "var(--muted)" }} /><input id="model-search" className="input" style={{ paddingLeft: 31 }} value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Qwen, Gemma, coder…" /></div></div>
          <div className="field"><label htmlFor="model-size">Largest model size</label><select id="model-size" className="select" value={maxParameters} onChange={(event) => setMaxParameters(Number(event.target.value))}>{[0.5, 1.5, 3, 4, 7, 8].map((number) => <option value={number} key={number}>Up to {number}B parameters</option>)}</select></div>
          <div className="field"><label htmlFor="model-context">Context to evaluate</label><select id="model-context" className="select" value={context} onChange={(event) => setContext(Number(event.target.value))}>{CONTEXTS.map((number) => <option value={number} key={number}>{number.toLocaleString()} tokens</option>)}</select></div>
          <div className="field"><label htmlFor="model-sort">Sort by</label><select id="model-sort" className="select" value={sort} onChange={(event) => setSort(event.target.value)}><option value="compatibility">Compatibility, then size</option><option value="smallest">Smallest download first</option><option value="largest">Largest download first</option></select></div>
        </div>
        <div className="grid grid-2 section-space">
          <div className="field"><label>Capabilities</label><div style={{ display: "flex", flexWrap: "wrap", gap: 11 }}>{CATEGORIES.map((category) => <label className="check-row" key={category} style={{ display: "inline-flex", alignItems: "center", gap: 5, color: "var(--ink-soft)", fontSize: 10 }}><input type="checkbox" checked={categories.includes(category)} onChange={(event) => setCategories((values) => event.target.checked ? [...values, category] : values.filter((value) => value !== category))} />{category}</label>)}</div></div>
          <div className="field"><label>Hardware preference</label><div style={{ display: "flex", gap: 16, alignItems: "center" }}><label className="check-row" style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 10, color: "var(--ink-soft)" }}><input type="checkbox" checked={gpuOnly} onChange={(event) => setGpuOnly(event.target.checked)} />GPU-friendly</label><label className="check-row" style={{ display: "inline-flex", alignItems: "center", gap: 5, fontSize: 10, color: "var(--ink-soft)" }}><input type="checkbox" checked={cpuOnly} onChange={(event) => setCpuOnly(event.target.checked)} />CPU-friendly</label></div></div>
        </div>
        <button className="button button-primary" style={{ marginTop: 16 }} onClick={() => void loadRecommendations()} disabled={loading}><RefreshCw size={13} />{loading ? "Evaluating memory fit…" : "Apply filters & evaluate"}</button>
      </Panel>

      {response && (
        <>
          <div className="section-heading section-space">
            <div><h2>Model catalogue</h2><p>{response.models.length} matches · parameter count is not compared directly with VRAM</p></div>
            <SourcePill tone="neutral">Official Ollama links · curated local metadata</SourcePill>
          </div>
          {response.models.length ? (
            <div className="grid grid-3">
              {response.models.map((model) => (
                <ModelCard key={model.tag} model={model} selected={selected.includes(model.name)} installed={installed.has(model.tag) || installed.has(model.name)} onSelect={() => setSelected((names) => names.includes(model.name) ? names.filter((name) => name !== model.name) : names.length < 4 ? [...names, model.name] : names)} onCopy={async () => {
                  try { await navigator.clipboard.writeText(`ollama pull ${model.tag}`); setCopied(model.tag); window.setTimeout(() => setCopied(""), 1600); }
                  catch { setError("Clipboard access is unavailable. You can select and copy the displayed Ollama command."); }
                }} copied={copied === model.tag} />
              ))}
            </div>
          ) : <div className="empty-state surface-flat">No models match these filters. Expand the model-size limit or remove a category.</div>}

          {compared.length > 0 && <Panel title={`Compare models · ${compared.length}/4`} description="Select up to four recommendations for a side-by-side resource comparison" className="section-space">
            <div className="table-wrap"><table><thead><tr><th>Model</th><th>Parameters</th><th>Quantization</th><th>Download</th><th>RAM estimate</th><th>VRAM estimate</th><th>Context</th><th>Compatibility</th><th>Inference</th></tr></thead><tbody>
              {compared.map((model) => <tr key={model.tag}><td><strong>{model.name}</strong></td><td>{model.parameters_b}B</td><td>{model.quantization}</td><td>{model.download_gb.toFixed(2)} GB</td><td>{model.ram_gb.toFixed(2)} GB</td><td>{model.vram_gb.toFixed(2)} GB</td><td>{model.recommended_context ? `${model.recommended_context.toLocaleString()} tokens` : "Not feasible"}</td><td><SourcePill tone={FIT_STYLE[model.fit]}>{model.fit}</SourcePill></td><td>{model.performance_category}</td></tr>)}
            </tbody></table></div>
          </Panel>}

          <div className="grid grid-2 section-space">
            <Panel title="Hardware upgrade considerations" description="Recommendations reflect current available capacity, not benchmark promises">
              <div className="grid" style={{ gap: 9 }}>{response.upgrade_suggestions.map((suggestion, index) => <div className="note" key={index}><Sparkles size={13} />{suggestion}</div>)}</div>
            </Panel>
            <Panel title="Local Ollama inventory" description="Optional request to 127.0.0.1:11434 · this does not download or run models">
              <button className="button" onClick={() => void inspectOllama()} disabled={ollamaBusy}><Server size={13} />{ollamaBusy ? "Checking localhost…" : "Check installed models"}</button>
              {ollama && <div className={`note ${ollama.available ? "" : "section-space"}`} style={{ marginTop: 12 }}><span className={ollama.available ? "health-dot" : ""} />{ollama.message}</div>}
              {ollama?.available && ollama.models.length > 0 && <div className="table-wrap section-space"><table><thead><tr><th>Installed model</th><th>Size</th><th>Last updated</th></tr></thead><tbody>{ollama.models.map((item) => <tr key={item.name}><td><strong>{item.name}</strong></td><td>{item.size_gb.toFixed(2)} GB</td><td>{item.modified_at ? new Date(item.modified_at).toLocaleDateString() : "—"}</td></tr>)}</tbody></table></div>}
              <p className="footer-note">Pull commands are display-only. The app never downloads a model without your action.</p>
            </Panel>
          </div>
        </>
      )}
      <p className="footer-note">Catalogue tags and download sizes are maintained from linked model pages and can change upstream. Runtime, KV cache, available memory, OS overhead, and disk headroom inform each fit label. Nothing is auto-downloaded.</p>
    </>
  );
}

function ModelCard({ model, selected, installed, onSelect, onCopy, copied }: {
  model: LocalModel; selected: boolean; installed: boolean; onSelect: () => void; onCopy: () => void; copied: boolean;
}) {
  return (
    <article className="model-card">
      <div className="insight-top">
        <div><div className="metric-caption">{model.family} · {model.parameters_b}B parameters</div><h3 style={{ marginTop: 5 }}>{model.name}</h3></div>
        <SourcePill tone={FIT_STYLE[model.fit]}>{model.fit}</SourcePill>
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 5, marginTop: 9 }}>
        {model.categories.map((category) => <span className="tag tag-neutral" key={category}>{category}</span>)}
        {installed && <span className="tag tag-green"><CheckCircle2 size={10} />Installed</span>}
      </div>
      <div className="model-stats">
        <Stat label="Quantization" value={model.quantization} />
        <Stat label="Download size" value={`${model.download_gb.toFixed(2)} GB`} />
        <Stat label="Estimated system RAM" value={`${model.ram_gb.toFixed(2)} GB`} />
        <Stat label="Estimated VRAM" value={`${model.vram_gb.toFixed(2)} GB`} />
        <Stat label="Recommended context" value={model.recommended_context ? `${model.recommended_context.toLocaleString()} tokens` : "Not feasible"} />
        <Stat label="Available storage" value={model.disk_fits ? "Sufficient headroom" : "Insufficient"} />
      </div>
      <div className="metric-caption" style={{ marginBottom: 8 }}><Cpu size={12} />{model.gpu_mode}</div>
      <div className="metric-caption" style={{ marginBottom: 8 }}><Download size={12} />{model.performance_category}</div>
      <p className="model-explanation">{model.explanation}</p>
      <div className="model-card-bottom">
        <a className="button" href={model.url} target="_blank" rel="noreferrer"><ExternalLink size={12} />Official model page</a>
        <button className="button" onClick={onCopy}>{copied ? <Check size={12} /> : <Copy size={12} />}{copied ? "Copied" : `ollama pull ${model.tag}`}</button>
        <label className="comparison-check"><input type="checkbox" checked={selected} onChange={onSelect} /> Compare</label>
      </div>
    </article>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return <div className="model-stat"><span>{label}</span><strong>{value}</strong></div>;
}

function HardwareTile({ icon, label, value, detail }: { icon: React.ReactNode; label: string; value: string; detail: string }) {
  return <div className="metric-card"><div className="metric-top"><span>{label}</span><span className="metric-icon">{icon}</span></div><div style={{ margin: "12px 0 5px", color: "var(--ink)", font: "700 13px 'Inter Variable',Inter,sans-serif", overflowWrap: "anywhere" }}>{value}</div><div className="metric-caption">{detail}</div></div>;
}

function InputField({ label, value, type = "text", min, max, step, onChange }: {
  label: string; value: string | number; type?: string; min?: number; max?: number; step?: number; onChange: (value: string) => void;
}) {
  const id = `hardware-${label.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
  return <div className="field"><label htmlFor={id}>{label}</label><input id={id} className="input" type={type} min={min} max={max} step={step} value={value} onChange={(event) => onChange(event.target.value)} /></div>;
}

function SlidersIcon() {
  return <MemoryStick size={14} />;
}
