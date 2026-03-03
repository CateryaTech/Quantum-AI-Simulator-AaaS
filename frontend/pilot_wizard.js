/**
 * pilot_wizard.js — Institutional Pilot Program Tools
 * =====================================================
 * Two components in one file:
 *
 *   1. PilotWizard       — 6-step onboarding wizard for new institutional clients
 *   2. ROIDashboard      — ROI analytics for active/completed pilots
 *   3. PilotProgramTools — Combined export (default)
 *
 * Features
 * ─────────
 * - Step-by-step guided setup with validation
 * - Sector-specific KPI presets (Finance, Healthcare, DeFi, General)
 * - Real-time ROI projection calculator
 * - Pilot success metrics with visual gauges
 * - Conversion funnel display
 * - Export pilot report as JSON
 *
 * Author : Ary HH <cateryatech@proton.me>
 * GitHub : https://github.com/cateryatech
 * License: MIT
 */

import React, { useState, useCallback, useEffect, useRef } from "react";

// ── Design tokens ─────────────────────────────────────────────────────────────
const T = {
  bg:      "#04080f",
  surface: "#0b1120",
  border:  "#1a2740",
  accent:  "#00e5ff",
  accent2: "#7c3aed",
  gold:    "#f0b429",
  success: "#22c55e",
  warn:    "#f59e0b",
  danger:  "#ef4444",
  text:    "#e2e8f0",
  muted:   "#64748b",
};

const CSS = `
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

  .pilot-root {
    font-family: 'Syne', sans-serif;
    background: ${T.bg};
    color: ${T.text};
    min-height: 100vh;
    padding: 0;
  }

  .pilot-header {
    padding: 24px 32px 0;
    border-bottom: 1px solid ${T.border};
    background: ${T.surface};
  }

  .pilot-title {
    font-size: 22px; font-weight: 800; letter-spacing: -0.01em;
    color: ${T.text};
  }

  .pilot-sub {
    font-size: 13px; color: ${T.muted}; margin-top: 4px; margin-bottom: 20px;
  }

  .pilot-tabs {
    display: flex; gap: 0; margin-top: 20px;
  }

  .pilot-tab {
    padding: 10px 24px;
    border: none; background: transparent;
    font-family: 'Syne', sans-serif;
    font-size: 13px; font-weight: 600;
    color: ${T.muted}; cursor: pointer;
    border-bottom: 2px solid transparent;
    transition: all 0.2s;
  }

  .pilot-tab.active { color: ${T.accent}; border-color: ${T.accent}; }
  .pilot-tab:hover  { color: ${T.text}; }

  .pilot-body { padding: 32px; }

  /* ── Wizard ── */
  .wizard-progress {
    display: flex; align-items: center; gap: 0;
    margin-bottom: 36px;
  }

  .wizard-step {
    display: flex; align-items: center; flex: 1;
  }

  .wizard-step-circle {
    width: 32px; height: 32px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 700;
    border: 2px solid ${T.border};
    background: ${T.surface};
    color: ${T.muted};
    transition: all 0.3s;
    flex-shrink: 0;
    position: relative; z-index: 1;
  }

  .wizard-step-circle.done {
    background: ${T.accent}; border-color: ${T.accent}; color: ${T.bg};
  }

  .wizard-step-circle.active {
    border-color: ${T.accent}; color: ${T.accent};
    box-shadow: 0 0 12px rgba(0,229,255,0.3);
  }

  .wizard-step-line {
    flex: 1; height: 2px;
    background: ${T.border};
    transition: background 0.3s;
    margin: 0 -1px;
  }

  .wizard-step-line.done { background: ${T.accent}; }

  .wizard-step-label {
    position: absolute; top: 38px; left: 50%; transform: translateX(-50%);
    font-size: 10px; color: ${T.muted}; white-space: nowrap;
    letter-spacing: 0.08em; text-transform: uppercase;
  }

  .wizard-card {
    background: ${T.surface};
    border: 1px solid ${T.border};
    border-radius: 10px;
    padding: 28px;
    max-width: 640px;
  }

  .wizard-card-title {
    font-size: 18px; font-weight: 700; margin-bottom: 6px;
    color: ${T.accent};
  }

  .wizard-card-desc {
    font-size: 13px; color: ${T.muted}; margin-bottom: 24px; line-height: 1.6;
  }

  /* ── Form elements ── */
  .pilot-label {
    display: block; font-size: 11px; font-weight: 700;
    letter-spacing: 0.1em; text-transform: uppercase;
    color: ${T.muted}; margin-bottom: 6px;
  }

  .pilot-input {
    width: 100%; padding: 10px 14px;
    background: ${T.bg};
    border: 1px solid ${T.border};
    border-radius: 6px;
    color: ${T.text};
    font-family: 'Syne', sans-serif;
    font-size: 13px;
    outline: none;
    transition: border-color 0.2s;
    margin-bottom: 16px;
  }

  .pilot-input:focus { border-color: ${T.accent}; }

  .pilot-select {
    width: 100%; padding: 10px 14px;
    background: ${T.bg};
    border: 1px solid ${T.border};
    border-radius: 6px;
    color: ${T.text};
    font-family: 'Syne', sans-serif;
    font-size: 13px;
    outline: none;
    cursor: pointer;
    margin-bottom: 16px;
    appearance: none;
  }

  .pilot-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }

  .pilot-checkbox-group { display: flex; flex-direction: column; gap: 10px; margin-bottom: 16px; }
  .pilot-checkbox {
    display: flex; align-items: center; gap: 10px;
    padding: 10px 12px;
    border: 1px solid ${T.border};
    border-radius: 6px; cursor: pointer;
    transition: all 0.15s;
    font-size: 13px;
  }
  .pilot-checkbox.checked { border-color: ${T.accent}; background: rgba(0,229,255,0.05); }
  .pilot-checkbox-box {
    width: 16px; height: 16px; border-radius: 3px;
    border: 2px solid ${T.border};
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0; transition: all 0.15s;
  }
  .pilot-checkbox.checked .pilot-checkbox-box { border-color: ${T.accent}; background: ${T.accent}; }

  /* ── Buttons ── */
  .pilot-btn-row { display: flex; gap: 12px; justify-content: flex-end; margin-top: 24px; }

  .pilot-btn {
    padding: 10px 24px;
    border-radius: 6px;
    font-family: 'Syne', sans-serif;
    font-size: 13px; font-weight: 700;
    cursor: pointer; border: none;
    transition: all 0.15s;
    letter-spacing: 0.03em;
  }

  .pilot-btn-primary {
    background: ${T.accent};
    color: ${T.bg};
  }
  .pilot-btn-primary:hover { opacity: 0.9; transform: translateY(-1px); }

  .pilot-btn-secondary {
    background: transparent;
    border: 1px solid ${T.border};
    color: ${T.text};
  }
  .pilot-btn-secondary:hover { border-color: ${T.accent}; color: ${T.accent}; }

  /* ── ROI dashboard ── */
  .roi-stats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 16px; margin-bottom: 28px;
  }

  .roi-stat {
    background: ${T.surface};
    border: 1px solid ${T.border};
    border-radius: 8px;
    padding: 18px;
    position: relative; overflow: hidden;
  }

  .roi-stat::before {
    content: ''; position: absolute;
    top: 0; left: 0; right: 0; height: 2px;
    background: var(--c);
  }

  .roi-stat-label { font-size: 10px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: ${T.muted}; margin-bottom: 8px; }
  .roi-stat-value { font-size: 26px; font-weight: 800; font-family: 'JetBrains Mono', monospace; color: var(--c); }
  .roi-stat-sub   { font-size: 11px; color: ${T.muted}; margin-top: 4px; }

  /* ── KPI gauges ── */
  .roi-gauges {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 16px; margin-bottom: 28px;
  }

  .roi-gauge {
    background: ${T.surface};
    border: 1px solid ${T.border};
    border-radius: 8px;
    padding: 16px;
  }

  .roi-gauge-label { font-size: 11px; color: ${T.muted}; margin-bottom: 8px; }

  .roi-gauge-bar {
    height: 8px; border-radius: 4px;
    background: ${T.border};
    overflow: hidden;
  }

  .roi-gauge-fill {
    height: 100%; border-radius: 4px;
    transition: width 0.8s ease;
  }

  .roi-gauge-values {
    display: flex; justify-content: space-between;
    font-size: 10px; font-family: 'JetBrains Mono', monospace;
    color: ${T.muted}; margin-top: 5px;
  }

  /* ── Funnel ── */
  .roi-funnel {
    background: ${T.surface};
    border: 1px solid ${T.border};
    border-radius: 8px;
    padding: 20px;
    margin-bottom: 28px;
  }

  .funnel-step {
    display: flex; align-items: center; gap: 14px;
    padding: 10px 0;
    border-bottom: 1px solid ${T.border};
  }
  .funnel-step:last-child { border-bottom: none; }

  .funnel-bar-wrap { flex: 1; }
  .funnel-bar { height: 28px; border-radius: 4px; transition: width 0.6s ease; }

  .funnel-label { width: 140px; font-size: 12px; color: ${T.muted}; flex-shrink: 0; }
  .funnel-count { width: 50px; text-align: right; font-family: 'JetBrains Mono', monospace; font-size: 12px; font-weight: 600; flex-shrink: 0; }

  /* ── Projection calculator ── */
  .roi-calc {
    background: ${T.surface};
    border: 1px solid ${T.border};
    border-radius: 8px;
    padding: 20px;
  }

  .roi-calc-title {
    font-size: 13px; font-weight: 700;
    color: ${T.accent}; margin-bottom: 16px;
    text-transform: uppercase; letter-spacing: 0.08em;
  }

  .roi-slider { width: 100%; accent-color: ${T.accent}; cursor: pointer; }

  .roi-result {
    display: grid; grid-template-columns: repeat(3, 1fr);
    gap: 12px; margin-top: 16px;
  }

  .roi-result-box {
    background: ${T.bg};
    border: 1px solid ${T.border};
    border-radius: 6px;
    padding: 12px; text-align: center;
  }

  .roi-result-val {
    font-size: 20px; font-weight: 800;
    font-family: 'JetBrains Mono', monospace;
    color: ${T.gold};
  }

  .roi-result-label { font-size: 10px; color: ${T.muted}; margin-top: 4px; }

  /* ── Success / completion ── */
  .wizard-success {
    text-align: center; padding: 40px 24px;
  }

  .wizard-success-icon {
    font-size: 48px; margin-bottom: 16px;
    animation: pop 0.5s cubic-bezier(0.34,1.56,0.64,1);
  }

  @keyframes pop { from { transform: scale(0); } to { transform: scale(1); } }

  .wizard-success-title { font-size: 22px; font-weight: 800; color: ${T.success}; }
  .wizard-success-sub   { font-size: 14px; color: ${T.muted}; margin-top: 8px; }
`;

// ── Sector KPI presets ─────────────────────────────────────────────────────────

const SECTOR_KPIS = {
  finance: {
    kpis: ["Portfolio Alpha (%)", "Risk-Adjusted Return", "Bias-Free Credit Score", "Regulatory Compliance Score"],
    roi_multiplier: 12, base_value: 5000, description: "Quantum portfolio optimisation for alpha generation",
  },
  healthcare: {
    kpis: ["Diagnostic Accuracy (%)", "HIPAA Compliance Score", "Bias-Free Outcome Rate", "Drug Discovery Speed"],
    roi_multiplier: 15, base_value: 8000, description: "Quantum neural networks for clinical diagnostics",
  },
  defi: {
    kpis: ["Protocol TVL Impact", "MEV Reduction (%)", "Audit Pass Rate", "Carbon Footprint (gCO2)"],
    roi_multiplier: 8, base_value: 6000, description: "Fair parameter tuning for DeFi protocols",
  },
  general: {
    kpis: ["Task Optimisation Gain (%)", "Ethical Audit Score", "Time-to-Insight (h)", "Compliance Score"],
    roi_multiplier: 6, base_value: 3000, description: "General quantum-ethical AI auditing",
  },
};

// ── Wizard steps ──────────────────────────────────────────────────────────────

const STEPS = [
  { id: "org",       label: "Organisation" },
  { id: "usecase",   label: "Use Case" },
  { id: "config",    label: "Configuration" },
  { id: "kpis",      label: "KPIs" },
  { id: "compliance", label: "Compliance" },
  { id: "launch",    label: "Launch" },
];

// ── Pilot Wizard component ────────────────────────────────────────────────────

const PilotWizard = ({ onComplete }) => {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({
    org_name: "", contact_email: "", org_size: "enterprise", industry: "",
    sector: "finance", sim_type: "qaoa", n_qubits: 4, user_role: "auditor",
    escalation_threshold: 0.70,
    kpis: [],
    region: "EU", gdpr: false, hipaa: false, eu_ai_act: false,
    pilot_duration_weeks: 8, budget_usd: 5000,
  });
  const [done, setDone] = useState(false);

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const stepValid = useCallback(() => {
    if (step === 0) return form.org_name.trim() && form.contact_email.includes("@");
    if (step === 1) return form.sector && form.sim_type;
    if (step === 3) return form.kpis.length >= 1;
    return true;
  }, [step, form]);

  const next = () => {
    if (step < STEPS.length - 1) setStep(s => s + 1);
    else {
      setDone(true);
      if (onComplete) onComplete(form);
    }
  };
  const prev = () => setStep(s => Math.max(0, s - 1));

  const toggleKPI = (kpi) => {
    set("kpis", form.kpis.includes(kpi)
      ? form.kpis.filter(k => k !== kpi)
      : [...form.kpis, kpi]
    );
  };

  const preset = SECTOR_KPIS[form.sector] || SECTOR_KPIS.general;

  if (done) {
    return (
      <div className="wizard-card">
        <div className="wizard-success">
          <div className="wizard-success-icon">🎉</div>
          <div className="wizard-success-title">Pilot Launched!</div>
          <div className="wizard-success-sub">
            {form.org_name} · {form.sector} · {form.pilot_duration_weeks} weeks
          </div>
          <div style={{ marginTop: 24, display: "flex", gap: 12, justifyContent: "center" }}>
            <button className="pilot-btn pilot-btn-primary" onClick={() => window.location.href = "/dashboard"}>
              Go to Dashboard →
            </button>
            <button className="pilot-btn pilot-btn-secondary" onClick={() => {
              const a = document.createElement("a");
              a.href = "data:text/json," + encodeURIComponent(JSON.stringify(form, null, 2));
              a.download = `pilot-${form.org_name.replace(/\s/g,"-")}.json`;
              a.click();
            }}>
              Download Config
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      {/* Progress bar */}
      <div className="wizard-progress" style={{ position: "relative", marginBottom: 52 }}>
        {STEPS.map((s, i) => (
          <React.Fragment key={s.id}>
            <div className="wizard-step" style={{ position: "relative" }}>
              <div className={`wizard-step-circle ${i < step ? "done" : i === step ? "active" : ""}`}>
                {i < step ? "✓" : i + 1}
                <span className="wizard-step-label">{s.label}</span>
              </div>
            </div>
            {i < STEPS.length - 1 && <div className={`wizard-step-line ${i < step ? "done" : ""}`} />}
          </React.Fragment>
        ))}
      </div>

      <div className="wizard-card">
        {/* Step 0: Organisation */}
        {step === 0 && (
          <>
            <div className="wizard-card-title">Organisation Details</div>
            <div className="wizard-card-desc">Tell us about your institution to tailor the pilot program.</div>
            <label className="pilot-label">Organisation Name</label>
            <input className="pilot-input" placeholder="e.g. Goldman Sachs AI Lab" value={form.org_name} onChange={e => set("org_name", e.target.value)} />
            <label className="pilot-label">Contact Email</label>
            <input className="pilot-input" type="email" placeholder="ai-team@company.com" value={form.contact_email} onChange={e => set("contact_email", e.target.value)} />
            <div className="pilot-grid">
              <div>
                <label className="pilot-label">Organisation Size</label>
                <select className="pilot-select" value={form.org_size} onChange={e => set("org_size", e.target.value)}>
                  <option value="startup">Startup (1–50)</option>
                  <option value="mid">Mid-Market (51–500)</option>
                  <option value="enterprise">Enterprise (500+)</option>
                  <option value="government">Government / NGO</option>
                </select>
              </div>
              <div>
                <label className="pilot-label">Industry</label>
                <input className="pilot-input" placeholder="e.g. Investment Banking" value={form.industry} onChange={e => set("industry", e.target.value)} />
              </div>
            </div>
          </>
        )}

        {/* Step 1: Use Case */}
        {step === 1 && (
          <>
            <div className="wizard-card-title">Use Case Selection</div>
            <div className="wizard-card-desc">Which sector and simulation type best fits your use case?</div>
            <label className="pilot-label">Sector</label>
            <select className="pilot-select" value={form.sector} onChange={e => set("sector", e.target.value)}>
              <option value="finance">Finance — Portfolio Optimisation, Credit Scoring</option>
              <option value="healthcare">Healthcare — Diagnostics, Drug Discovery</option>
              <option value="defi">DeFi — Smart Contract Auditing, Parameter Tuning</option>
              <option value="general">General — Custom AI Auditing</option>
            </select>
            <div style={{ fontSize: 12, color: T.muted, marginBottom: 16, marginTop: -10 }}>
              {preset.description}
            </div>
            <label className="pilot-label">Simulation Type</label>
            <select className="pilot-select" value={form.sim_type} onChange={e => set("sim_type", e.target.value)}>
              <option value="qaoa">QAOA — Combinatorial Optimisation</option>
              <option value="quantum_nn">Quantum Neural Network — Classification / Diagnosis</option>
              <option value="vqe">VQE — Quantum Chemistry / Drug Discovery</option>
            </select>
            <label className="pilot-label">Number of Qubits</label>
            <input className="pilot-input" type="number" min={2} max={20} value={form.n_qubits} onChange={e => set("n_qubits", +e.target.value)} />
          </>
        )}

        {/* Step 2: Configuration */}
        {step === 2 && (
          <>
            <div className="wizard-card-title">Access Configuration</div>
            <div className="wizard-card-desc">Set user roles and safety thresholds for the pilot team.</div>
            <label className="pilot-label">User Role</label>
            <select className="pilot-select" value={form.user_role} onChange={e => set("user_role", e.target.value)}>
              <option value="viewer">Viewer — Read-only access to reports</option>
              <option value="auditor">Auditor — Run simulations and audits</option>
              <option value="admin">Admin — Full access including approvals and DAO</option>
            </select>
            <label className="pilot-label">
              Escalation Threshold — {form.escalation_threshold} (trigger human review above this risk)
            </label>
            <input className="roi-slider" type="range" min={0.3} max={0.95} step={0.05}
              value={form.escalation_threshold} onChange={e => set("escalation_threshold", +e.target.value)} />
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, color: T.muted, marginBottom: 16 }}>
              <span>0.30 (very sensitive)</span><span>0.95 (only critical)</span>
            </div>
            <div className="pilot-grid">
              <div>
                <label className="pilot-label">Pilot Duration (weeks)</label>
                <input className="pilot-input" type="number" min={2} max={52} value={form.pilot_duration_weeks} onChange={e => set("pilot_duration_weeks", +e.target.value)} />
              </div>
              <div>
                <label className="pilot-label">Budget (USD)</label>
                <input className="pilot-input" type="number" min={1000} step={500} value={form.budget_usd} onChange={e => set("budget_usd", +e.target.value)} />
              </div>
            </div>
          </>
        )}

        {/* Step 3: KPIs */}
        {step === 3 && (
          <>
            <div className="wizard-card-title">Key Performance Indicators</div>
            <div className="wizard-card-desc">Select the KPIs you want to track during the pilot. Choose at least one.</div>
            <div className="pilot-checkbox-group">
              {preset.kpis.map(kpi => (
                <div
                  key={kpi}
                  className={`pilot-checkbox ${form.kpis.includes(kpi) ? "checked" : ""}`}
                  onClick={() => toggleKPI(kpi)}
                >
                  <div className="pilot-checkbox-box">{form.kpis.includes(kpi) && "✓"}</div>
                  {kpi}
                </div>
              ))}
            </div>
            {form.kpis.length === 0 && (
              <div style={{ fontSize: 12, color: T.danger }}>Please select at least one KPI</div>
            )}
          </>
        )}

        {/* Step 4: Compliance */}
        {step === 4 && (
          <>
            <div className="wizard-card-title">Compliance Requirements</div>
            <div className="wizard-card-desc">Select the regulatory frameworks applicable to your organisation.</div>
            <label className="pilot-label">Primary Regulatory Region</label>
            <select className="pilot-select" value={form.region} onChange={e => set("region", e.target.value)}>
              <option value="EU">European Union (GDPR, EU AI Act)</option>
              <option value="US">United States (CCPA, HIPAA, SR 11-7)</option>
              <option value="UAE">UAE (DIFC Data Protection)</option>
              <option value="GLOBAL">Global (Combined Framework)</option>
            </select>
            <div className="pilot-checkbox-group">
              {[
                { key: "gdpr",       label: "GDPR / EU AI Act compliance required" },
                { key: "hipaa",      label: "HIPAA compliance required (Healthcare)" },
                { key: "eu_ai_act",  label: "EU AI Act Annex III — high-risk sector" },
              ].map(({ key, label }) => (
                <div key={key} className={`pilot-checkbox ${form[key] ? "checked" : ""}`} onClick={() => set(key, !form[key])}>
                  <div className="pilot-checkbox-box">{form[key] && "✓"}</div>
                  {label}
                </div>
              ))}
            </div>
          </>
        )}

        {/* Step 5: Launch */}
        {step === 5 && (
          <>
            <div className="wizard-card-title">Launch Pilot</div>
            <div className="wizard-card-desc">Review your pilot configuration before launch.</div>
            {[
              ["Organisation",  form.org_name + " · " + form.contact_email],
              ["Sector",        form.sector + " / " + form.sim_type],
              ["Qubits",        form.n_qubits + " logical qubits"],
              ["User Role",     form.user_role],
              ["Escalation",    "≥ " + form.escalation_threshold],
              ["Duration",      form.pilot_duration_weeks + " weeks · $" + form.budget_usd.toLocaleString()],
              ["KPIs",          form.kpis.join(", ") || "None selected"],
              ["Region",        form.region + (form.gdpr ? " · GDPR" : "") + (form.hipaa ? " · HIPAA" : "")],
            ].map(([k, v]) => (
              <div key={k} style={{ display: "flex", gap: 12, marginBottom: 10, fontSize: 13 }}>
                <span style={{ color: T.muted, width: 120, flexShrink: 0 }}>{k}</span>
                <span style={{ fontFamily: "JetBrains Mono", fontSize: 12 }}>{v}</span>
              </div>
            ))}
          </>
        )}

        <div className="pilot-btn-row">
          {step > 0 && <button className="pilot-btn pilot-btn-secondary" onClick={prev}>← Back</button>}
          <button
            className="pilot-btn pilot-btn-primary"
            onClick={next}
            disabled={!stepValid()}
            style={{ opacity: stepValid() ? 1 : 0.4 }}
          >
            {step === STEPS.length - 1 ? "🚀 Launch Pilot" : "Continue →"}
          </button>
        </div>
      </div>
    </div>
  );
};

// ── ROI Dashboard ─────────────────────────────────────────────────────────────

const FUNNEL = [
  { label: "Leads Generated",    count: 1240, color: T.accent2 },
  { label: "Demo Requested",      count: 580,  color: T.accent },
  { label: "Pilot Started",       count: 142,  color: T.gold },
  { label: "Pilot Completed",     count: 89,   color: T.warn },
  { label: "Converted to Paid",   count: 54,   color: T.success },
];

const ROIDashboard = ({ pilotConfig }) => {
  const [sims, setSims] = useState(60);
  const [months, setMonths] = useState(12);
  const sector = pilotConfig?.sector || "finance";
  const preset = SECTOR_KPIS[sector];

  const mrr    = sims * 8.3;   // $8.30/sim average
  const arr    = mrr * months;
  const savings = arr * 0.22;  // 22% efficiency uplift

  const kpis = [
    { label: "Ethical Audit Score",    current: 84.2, target: 90, color: T.success },
    { label: "Bias Detection Rate",    current: 91,   target: 95, color: T.accent },
    { label: "Compliance Pass Rate",   current: 78,   target: 85, color: T.gold },
    { label: "Time-to-Audit (min)",    current: 3.2,  target: 2.0, color: T.warn, lower_better: true },
    { label: "Green Score (CO₂)",      current: 75,   target: 90, color: T.success },
    { label: "HITL Escalations/week",  current: 4,    target: 2,  color: T.accent2, lower_better: true },
  ];

  return (
    <div>
      {/* Overview stats */}
      <div className="roi-stats">
        {[
          { label: "Simulations Run",       val: "1,842",    sub: "This pilot period",  c: T.accent },
          { label: "Audits Completed",       val: "1,719",    sub: "93.3% success rate", c: T.success },
          { label: "Certificates Issued",    val: "312",      sub: "On-chain NFT",       c: T.gold },
          { label: "Pilot ARR Projection",   val: `$${(arr/1000).toFixed(0)}k`, sub: `at ${sims} sims/mo`, c: T.accent2 },
          { label: "CO₂ Saved vs Cloud",    val: "2.4kg",    sub: "vs GPU-only compute", c: T.success },
          { label: "Escalations Resolved",  val: "28/31",    sub: "90% HITL resolution", c: T.warn },
        ].map((s, i) => (
          <div className="roi-stat" key={i} style={{ "--c": s.c }}>
            <div className="roi-stat-label">{s.label}</div>
            <div className="roi-stat-value">{s.val}</div>
            <div className="roi-stat-sub">{s.sub}</div>
          </div>
        ))}
      </div>

      {/* KPI gauges */}
      <div style={{ fontSize: 13, fontWeight: 700, color: T.accent, letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 12 }}>
        KPI Tracker
      </div>
      <div className="roi-gauges">
        {kpis.map(k => {
          const pct = k.lower_better
            ? Math.max(0, Math.min(100, (k.target / k.current) * 100))
            : Math.min(100, (k.current / k.target) * 100);
          const col = pct >= 90 ? T.success : pct >= 70 ? T.gold : T.warn;
          return (
            <div className="roi-gauge" key={k.label}>
              <div className="roi-gauge-label">{k.label}</div>
              <div className="roi-gauge-bar">
                <div className="roi-gauge-fill" style={{ width: `${pct}%`, background: col }} />
              </div>
              <div className="roi-gauge-values">
                <span style={{ color: col }}>{k.current}{k.lower_better ? "" : ""}</span>
                <span>Target: {k.target}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* ROI calculator */}
      <div className="roi-calc">
        <div className="roi-calc-title">⊕ ROI Projection Calculator</div>
        <label className="pilot-label">Monthly Simulations: {sims}</label>
        <input className="roi-slider" type="range" min={10} max={300} value={sims} onChange={e => setSims(+e.target.value)} />
        <label className="pilot-label" style={{ marginTop: 12 }}>Contract Duration: {months} months</label>
        <input className="roi-slider" type="range" min={1} max={36} value={months} onChange={e => setMonths(+e.target.value)} />
        <div className="roi-result">
          <div className="roi-result-box">
            <div className="roi-result-val">${mrr.toLocaleString(undefined, {maximumFractionDigits:0})}</div>
            <div className="roi-result-label">Projected MRR</div>
          </div>
          <div className="roi-result-box">
            <div className="roi-result-val">${(arr/1000).toFixed(1)}k</div>
            <div className="roi-result-label">Projected ARR</div>
          </div>
          <div className="roi-result-box">
            <div className="roi-result-val">${(savings/1000).toFixed(1)}k</div>
            <div className="roi-result-label">Cost Savings (22%)</div>
          </div>
        </div>
      </div>

      {/* Conversion funnel */}
      <div className="roi-funnel" style={{ marginTop: 24 }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: T.accent, letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 16 }}>
          Conversion Funnel
        </div>
        {FUNNEL.map((s, i) => (
          <div className="funnel-step" key={s.label}>
            <div className="funnel-label">{s.label}</div>
            <div className="funnel-bar-wrap">
              <div className="funnel-bar" style={{
                width: `${(s.count / FUNNEL[0].count) * 100}%`,
                background: s.color,
                opacity: 0.7 + i * 0.06,
              }} />
            </div>
            <div className="funnel-count">{s.count.toLocaleString()}</div>
          </div>
        ))}
        <div style={{ fontSize: 11, color: T.muted, marginTop: 12, fontFamily: "JetBrains Mono" }}>
          Overall conversion: {((FUNNEL[4].count / FUNNEL[0].count) * 100).toFixed(1)}% (lead → paid)
        </div>
      </div>
    </div>
  );
};

// ── Combined export ───────────────────────────────────────────────────────────

/**
 * PilotProgramTools — default export.
 * Combines the wizard and ROI dashboard in tabbed interface.
 *
 * Props:
 *   initialTab   : "wizard" | "roi" (default "wizard")
 *   onPilotStart : callback(pilotConfig) — called when wizard completes
 *   apiBase      : string (default "/api/v1")
 */
const PilotProgramTools = ({
  initialTab   = "wizard",
  onPilotStart,
  apiBase      = "/api/v1",
}) => {
  const [tab,         setTab]         = useState(initialTab);
  const [pilotConfig, setPilotConfig] = useState(null);
  const styleRef = useRef(null);

  useEffect(() => {
    if (styleRef.current) return;
    const el = document.createElement("style");
    el.textContent = CSS;
    document.head.appendChild(el);
    styleRef.current = el;
  }, []);

  const handleComplete = useCallback((config) => {
    setPilotConfig(config);
    if (onPilotStart) onPilotStart(config);
    // Post to backend
    fetch(`${apiBase}/pilots`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(config),
    }).catch(() => {});
    // Switch to ROI tab after a beat
    setTimeout(() => setTab("roi"), 1200);
  }, [apiBase, onPilotStart]);

  return (
    <div className="pilot-root">
      <div className="pilot-header">
        <div className="pilot-title">Pilot Program Center</div>
        <div className="pilot-sub">CATERYA Tech · Institutional Trial Management</div>
        <div className="pilot-tabs">
          <button className={`pilot-tab ${tab === "wizard" ? "active" : ""}`} onClick={() => setTab("wizard")}>
            Onboarding Wizard
          </button>
          <button className={`pilot-tab ${tab === "roi" ? "active" : ""}`} onClick={() => setTab("roi")}>
            ROI Analytics
          </button>
        </div>
      </div>

      <div className="pilot-body">
        {tab === "wizard" && <PilotWizard onComplete={handleComplete} />}
        {tab === "roi"    && <ROIDashboard pilotConfig={pilotConfig} />}
      </div>
    </div>
  );
};

export default PilotProgramTools;
export { PilotWizard, ROIDashboard };
