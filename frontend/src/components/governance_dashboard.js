/**
 * GovernanceDashboard.js
 * AI Governance Council Dashboard — Quantum-Ethical AI Platform
 *
 * Panels:
 *   1. Overview stats
 *   2. Human-in-the-Loop approval queue
 *   3. DAO proposal voting
 *   4. AI agent health monitor
 *   5. AIBOM (AI Bill of Materials) transparency registry
 *
 * Author : Ary HH <cateryatech@proton.me>
 * GitHub : https://github.com/cateryatech
 * License: MIT
 */

import React, { useState, useEffect, useCallback, useRef } from "react";

// ── Design tokens ─────────────────────────────────────────────────────────────
const T = {
  bg:       "#04080f",
  surface:  "#0b1120",
  border:   "#1a2740",
  accent:   "#00e5ff",
  accent2:  "#7c3aed",
  gold:     "#f0b429",
  danger:   "#ef4444",
  success:  "#22c55e",
  warn:     "#f59e0b",
  text:     "#e2e8f0",
  muted:    "#64748b",
};

const css = `
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  .gov-root {
    font-family: 'Syne', sans-serif;
    background: ${T.bg};
    color: ${T.text};
    min-height: 100vh;
    padding: 0;
    overflow-x: hidden;
  }

  /* Scanline texture overlay */
  .gov-root::before {
    content: '';
    position: fixed; inset: 0;
    background: repeating-linear-gradient(
      0deg,
      transparent,
      transparent 2px,
      rgba(0,229,255,0.012) 2px,
      rgba(0,229,255,0.012) 4px
    );
    pointer-events: none; z-index: 0;
  }

  .gov-header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 20px 32px;
    border-bottom: 1px solid ${T.border};
    background: linear-gradient(90deg, rgba(0,229,255,0.05) 0%, transparent 60%);
    position: sticky; top: 0; z-index: 100;
    backdrop-filter: blur(12px);
  }

  .gov-logo {
    display: flex; align-items: center; gap: 12px;
  }

  .gov-logo-hex {
    width: 36px; height: 36px;
    background: linear-gradient(135deg, ${T.accent}, ${T.accent2});
    clip-path: polygon(50% 0%, 93% 25%, 93% 75%, 50% 100%, 7% 75%, 7% 25%);
    display: flex; align-items: center; justify-content: center;
    font-size: 14px; font-weight: 800;
    animation: pulse-hex 3s ease-in-out infinite;
  }

  @keyframes pulse-hex {
    0%, 100% { box-shadow: 0 0 0 0 rgba(0,229,255,0.4); }
    50%       { box-shadow: 0 0 0 8px rgba(0,229,255,0); }
  }

  .gov-logo-text { font-size: 15px; font-weight: 700; letter-spacing: 0.05em; }
  .gov-logo-sub  { font-size: 10px; color: ${T.muted}; letter-spacing: 0.15em; text-transform: uppercase; }

  .gov-status-bar {
    display: flex; align-items: center; gap: 20px;
    font-family: 'JetBrains Mono', monospace; font-size: 11px;
  }

  .gov-status-dot {
    width: 7px; height: 7px; border-radius: 50%;
    background: ${T.success};
    box-shadow: 0 0 8px ${T.success};
    animation: blink 2s ease-in-out infinite;
  }

  @keyframes blink { 50% { opacity: 0.4; } }

  .gov-nav {
    display: flex; gap: 4px;
    padding: 16px 32px;
    border-bottom: 1px solid ${T.border};
    overflow-x: auto;
    background: ${T.surface};
  }

  .gov-nav-btn {
    padding: 8px 20px;
    border: 1px solid transparent;
    border-radius: 4px;
    background: transparent;
    color: ${T.muted};
    font-family: 'Syne', sans-serif;
    font-size: 13px; font-weight: 600;
    cursor: pointer;
    transition: all 0.2s;
    white-space: nowrap;
    letter-spacing: 0.03em;
  }

  .gov-nav-btn:hover {
    color: ${T.text};
    border-color: ${T.border};
  }

  .gov-nav-btn.active {
    background: rgba(0,229,255,0.08);
    border-color: ${T.accent};
    color: ${T.accent};
  }

  .gov-main {
    padding: 32px;
    position: relative; z-index: 1;
  }

  /* ── Stat cards ── */
  .gov-stats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
    margin-bottom: 32px;
  }

  .gov-stat {
    background: ${T.surface};
    border: 1px solid ${T.border};
    border-radius: 8px;
    padding: 20px;
    position: relative;
    overflow: hidden;
    transition: border-color 0.2s;
  }

  .gov-stat::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 2px;
    background: var(--accent-color, ${T.accent});
  }

  .gov-stat:hover { border-color: var(--accent-color, ${T.accent}); }

  .gov-stat-label {
    font-size: 10px; font-weight: 600; letter-spacing: 0.12em;
    text-transform: uppercase; color: ${T.muted};
    margin-bottom: 8px;
  }

  .gov-stat-value {
    font-size: 32px; font-weight: 800; line-height: 1;
    color: var(--accent-color, ${T.text});
    font-family: 'JetBrains Mono', monospace;
  }

  .gov-stat-sub {
    font-size: 11px; color: ${T.muted};
    margin-top: 6px;
  }

  /* ── Content panels ── */
  .gov-panel {
    background: ${T.surface};
    border: 1px solid ${T.border};
    border-radius: 8px;
    overflow: hidden;
    margin-bottom: 24px;
  }

  .gov-panel-head {
    padding: 16px 20px;
    border-bottom: 1px solid ${T.border};
    display: flex; align-items: center; justify-content: space-between;
    background: rgba(0,229,255,0.03);
  }

  .gov-panel-title {
    font-size: 13px; font-weight: 700; letter-spacing: 0.06em;
    text-transform: uppercase; color: ${T.accent};
  }

  .gov-panel-body { padding: 20px; }

  /* ── Approval queue ── */
  .gov-approval-item {
    display: grid;
    grid-template-columns: 1fr auto auto;
    gap: 12px; align-items: center;
    padding: 14px 16px;
    border: 1px solid ${T.border};
    border-radius: 6px;
    margin-bottom: 10px;
    transition: border-color 0.2s, background 0.2s;
    background: rgba(255,255,255,0.01);
  }

  .gov-approval-item:hover { background: rgba(0,229,255,0.03); border-color: rgba(0,229,255,0.3); }

  .gov-approval-title { font-size: 13px; font-weight: 600; }
  .gov-approval-meta { font-size: 11px; color: ${T.muted}; margin-top: 3px; font-family: 'JetBrains Mono', monospace; }

  .gov-risk-badge {
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 10px; font-weight: 700; letter-spacing: 0.08em;
    text-transform: uppercase;
  }

  .risk-low      { background: rgba(34,197,94,0.15);  color: ${T.success}; border: 1px solid rgba(34,197,94,0.3); }
  .risk-medium   { background: rgba(245,158,11,0.15); color: ${T.warn};    border: 1px solid rgba(245,158,11,0.3); }
  .risk-high     { background: rgba(239,68,68,0.15);  color: ${T.danger};  border: 1px solid rgba(239,68,68,0.3); }
  .risk-critical { background: rgba(239,68,68,0.25);  color: #ff6b6b;      border: 1px solid rgba(239,68,68,0.5); animation: flash 1.5s ease-in-out infinite; }

  @keyframes flash { 50% { opacity: 0.6; } }

  .gov-btn-group { display: flex; gap: 8px; }

  .gov-btn {
    padding: 6px 14px;
    border-radius: 4px;
    font-family: 'Syne', sans-serif;
    font-size: 12px; font-weight: 600;
    cursor: pointer; border: none;
    transition: all 0.15s;
    letter-spacing: 0.03em;
  }

  .gov-btn-approve { background: rgba(34,197,94,0.15); color: ${T.success}; border: 1px solid rgba(34,197,94,0.4); }
  .gov-btn-approve:hover { background: rgba(34,197,94,0.25); }
  .gov-btn-reject  { background: rgba(239,68,68,0.12); color: ${T.danger};  border: 1px solid rgba(239,68,68,0.3); }
  .gov-btn-reject:hover { background: rgba(239,68,68,0.22); }
  .gov-btn-primary { background: rgba(0,229,255,0.12); color: ${T.accent};  border: 1px solid rgba(0,229,255,0.4); }
  .gov-btn-primary:hover { background: rgba(0,229,255,0.22); }

  /* ── DAO proposals ── */
  .gov-proposal {
    border: 1px solid ${T.border};
    border-radius: 6px;
    padding: 16px;
    margin-bottom: 12px;
    transition: border-color 0.2s;
  }

  .gov-proposal:hover { border-color: rgba(124,58,237,0.4); }

  .gov-proposal-top {
    display: flex; justify-content: space-between; align-items: flex-start;
    margin-bottom: 10px;
  }

  .gov-proposal-id {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px; color: ${T.muted};
  }

  .gov-vote-bar {
    height: 6px; border-radius: 3px;
    background: ${T.border};
    margin: 10px 0 6px;
    overflow: hidden;
  }

  .gov-vote-fill {
    height: 100%; border-radius: 3px;
    background: linear-gradient(90deg, ${T.success}, ${T.accent});
    transition: width 0.6s ease;
  }

  .gov-vote-labels {
    display: flex; justify-content: space-between;
    font-size: 10px; color: ${T.muted};
    font-family: 'JetBrains Mono', monospace;
  }

  .gov-vote-btns { display: flex; gap: 8px; margin-top: 12px; }

  .gov-vote-btn {
    flex: 1; padding: 6px;
    border-radius: 4px; font-size: 12px; font-weight: 600;
    cursor: pointer; border: none; transition: all 0.15s;
    font-family: 'Syne', sans-serif;
  }

  .vote-for     { background: rgba(34,197,94,0.12); color: ${T.success}; border: 1px solid rgba(34,197,94,0.3); }
  .vote-against { background: rgba(239,68,68,0.12); color: ${T.danger};  border: 1px solid rgba(239,68,68,0.3); }
  .vote-abstain { background: rgba(100,116,139,0.12); color: ${T.muted}; border: 1px solid ${T.border}; }
  .vote-for:hover     { background: rgba(34,197,94,0.22); }
  .vote-against:hover { background: rgba(239,68,68,0.22); }
  .vote-abstain:hover { background: rgba(100,116,139,0.22); }
  .voted { opacity: 0.5; cursor: not-allowed; }

  /* ── Agent monitor ── */
  .gov-agents {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
    gap: 12px;
  }

  .gov-agent {
    border: 1px solid ${T.border};
    border-radius: 6px;
    padding: 14px;
    position: relative;
    transition: border-color 0.2s;
  }

  .gov-agent.healthy { border-color: rgba(34,197,94,0.2); }
  .gov-agent.warn    { border-color: rgba(245,158,11,0.3); }
  .gov-agent.error   { border-color: rgba(239,68,68,0.3); }

  .gov-agent-name { font-size: 13px; font-weight: 700; margin-bottom: 4px; }

  .gov-agent-status {
    display: flex; align-items: center; gap: 6px;
    font-size: 11px; color: ${T.muted};
    font-family: 'JetBrains Mono', monospace;
  }

  .agent-dot {
    width: 6px; height: 6px; border-radius: 50%;
    flex-shrink: 0;
  }

  .agent-dot.healthy { background: ${T.success}; box-shadow: 0 0 6px ${T.success}; animation: blink 2s infinite; }
  .agent-dot.warn    { background: ${T.warn};    box-shadow: 0 0 6px ${T.warn}; }
  .agent-dot.error   { background: ${T.danger};  box-shadow: 0 0 6px ${T.danger}; animation: blink 0.8s infinite; }

  .gov-agent-metrics {
    margin-top: 10px;
    display: flex; gap: 16px;
  }

  .gov-agent-metric { font-size: 10px; color: ${T.muted}; font-family: 'JetBrains Mono', monospace; }
  .gov-agent-metric-val { font-size: 14px; font-weight: 600; color: ${T.text}; }

  /* ── AIBOM ── */
  .gov-aibom-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }

  .gov-aibom-table th {
    padding: 10px 12px;
    text-align: left;
    font-size: 10px; font-weight: 700;
    letter-spacing: 0.12em; text-transform: uppercase;
    color: ${T.muted};
    border-bottom: 1px solid ${T.border};
  }

  .gov-aibom-table td {
    padding: 10px 12px;
    border-bottom: 1px solid rgba(26,39,64,0.5);
    font-family: 'JetBrains Mono', monospace;
  }

  .gov-aibom-table tr:hover td { background: rgba(0,229,255,0.03); }

  .aibom-status {
    padding: 2px 8px; border-radius: 3px;
    font-size: 9px; font-weight: 700; letter-spacing: 0.1em;
    text-transform: uppercase;
  }

  .aibom-ok      { background: rgba(34,197,94,0.15); color: ${T.success}; }
  .aibom-review  { background: rgba(245,158,11,0.15); color: ${T.warn}; }
  .aibom-flagged { background: rgba(239,68,68,0.15); color: ${T.danger}; }

  /* ── Escalation banner ── */
  .gov-escalation {
    display: flex; align-items: center; gap: 12px;
    padding: 12px 16px;
    background: rgba(239,68,68,0.08);
    border: 1px solid rgba(239,68,68,0.3);
    border-radius: 6px;
    margin-bottom: 16px;
    animation: slide-in 0.3s ease;
  }

  @keyframes slide-in { from { opacity: 0; transform: translateY(-8px); } }

  .gov-escalation-icon { font-size: 18px; flex-shrink: 0; }
  .gov-escalation-text { font-size: 13px; flex: 1; }
  .gov-escalation-title { font-weight: 700; color: ${T.danger}; }

  /* ── Toast ── */
  .gov-toast {
    position: fixed; bottom: 24px; right: 24px;
    background: ${T.surface};
    border: 1px solid ${T.accent};
    border-radius: 6px;
    padding: 12px 16px;
    font-size: 13px;
    z-index: 999;
    animation: toast-in 0.3s ease;
    box-shadow: 0 4px 24px rgba(0,0,0,0.4);
    max-width: 320px;
  }

  @keyframes toast-in {
    from { opacity: 0; transform: translateY(12px); }
    to   { opacity: 1; transform: translateY(0); }
  }

  /* ── Role badge ── */
  .role-admin   { color: ${T.gold}; }
  .role-auditor { color: ${T.accent}; }
  .role-viewer  { color: ${T.muted}; }

  /* ── Empty state ── */
  .gov-empty {
    text-align: center; padding: 40px;
    color: ${T.muted}; font-size: 13px;
  }

  /* ── Loading ── */
  .gov-shimmer {
    background: linear-gradient(90deg, ${T.surface} 25%, rgba(255,255,255,0.04) 50%, ${T.surface} 75%);
    background-size: 200% 100%;
    animation: shimmer 1.4s infinite;
    border-radius: 4px; height: 16px; margin-bottom: 8px;
  }

  @keyframes shimmer { to { background-position: -200% 0; } }

  .tag-quorum { color: ${T.accent2}; font-size: 10px; font-family: 'JetBrains Mono', monospace; }
`;

// ── Seed data ─────────────────────────────────────────────────────────────────

const SEED_APPROVALS = [
  {
    id: "hitl-001", title: "QAOA Portfolio Optimization — Goldman Sachs",
    type: "EU AI Act Annex III Deployment", risk: "HIGH",
    sector: "finance", qubits: 8, score: 74.2,
    submitted: "2026-03-01T09:15:00Z", status: "pending",
  },
  {
    id: "hitl-002", title: "Quantum Neural Net — NHS Diagnostics",
    type: "Healthcare High-Risk Deployment", risk: "CRITICAL",
    sector: "healthcare", qubits: 10, score: 61.8,
    submitted: "2026-03-01T11:30:00Z", status: "pending",
  },
  {
    id: "hitl-003", title: "VQE Drug Discovery — Pfizer R&D",
    type: "Parameter Change: epsilon_dp 0.5→0.1", risk: "MEDIUM",
    sector: "healthcare", qubits: 6, score: 82.4,
    submitted: "2026-03-02T08:00:00Z", status: "pending",
  },
  {
    id: "hitl-004", title: "QAOA Logistics — DHL SupplyChain",
    type: "Minimal-Risk Re-Certification", risk: "LOW",
    sector: "general", qubits: 4, score: 91.0,
    submitted: "2026-03-02T10:00:00Z", status: "pending",
  },
];

const SEED_PROPOSALS = [
  {
    id: "QE-007", title: "Enable Thermal Relaxation Noise by Default for Real Hardware Prep",
    category: "FeatureAddition", votes_for: 1480, votes_against: 320, votes_abstain: 110,
    quorum: 1000, ends: "2026-03-08", ethics_score: 82, voted: null,
    description: "Prepares simulation environment for future IBM/Google hardware integration.",
  },
  {
    id: "QE-008", title: "Reduce Free Tier Simulation Limit: 2→1/month",
    category: "FeeStructure", votes_for: 540, votes_against: 1650, votes_abstain: 230,
    quorum: 1000, ends: "2026-03-10", ethics_score: 45, voted: null,
    description: "Cost reduction measure. High community opposition due to access concerns.",
  },
  {
    id: "QE-009", title: "Add CCPA Compliance Module for US Market Expansion",
    category: "ComplianceUpdate", votes_for: 2100, votes_against: 180, votes_abstain: 95,
    quorum: 1000, ends: "2026-03-12", ethics_score: 91, voted: null,
    description: "Required for US institutional clients. California Privacy Rights Act alignment.",
  },
];

const SEED_AGENTS = [
  { id: "agent-quantum",   name: "QuantumSim Agent",     status: "healthy", tasks: 142, latency_ms: 38,  error_rate: 0.002 },
  { id: "agent-audit",     name: "Ethical Audit Agent",  status: "healthy", tasks: 89,  latency_ms: 55,  error_rate: 0.001 },
  { id: "agent-cert",      name: "Certificate Agent",    status: "warn",    tasks: 34,  latency_ms: 210, error_rate: 0.018 },
  { id: "agent-llm",       name: "LLM Analysis Agent",   status: "healthy", tasks: 267, latency_ms: 290, error_rate: 0.003 },
  { id: "agent-anomaly",   name: "Anomaly Detector",     status: "healthy", tasks: 1842, latency_ms: 12, error_rate: 0.000 },
  { id: "agent-export",    name: "Export Agent",         status: "error",   tasks: 7,   latency_ms: 850, error_rate: 0.143 },
];

const SEED_AIBOM = [
  { component: "QuTiP", version: "5.0.2", type: "Quantum Sim",  license: "BSD-3",  risk: "low",    status: "ok" },
  { component: "SHAP",  version: "0.44",  type: "Explainability", license: "MIT", risk: "low",    status: "ok" },
  { component: "Web3.py", version: "6.15", type: "Blockchain",  license: "MIT",  risk: "medium", status: "review" },
  { component: "CrewAI", version: "0.28", type: "Multi-Agent",  license: "MIT",  risk: "medium", status: "review" },
  { component: "Groq API", version: "0.8", type: "LLM Gateway", license: "Proprietary", risk: "high", status: "review" },
  { component: "Auth0 SDK", version: "2.9", type: "Auth",       license: "MIT",  risk: "low",    status: "ok" },
  { component: "scikit-learn", version: "1.4", type: "ML",      license: "BSD-3", risk: "low",   status: "ok" },
  { component: "FastAPI", version: "0.110", type: "Backend",    license: "MIT",  risk: "low",    status: "ok" },
];

// ── Helpers ───────────────────────────────────────────────────────────────────

const fmt_time = (iso) => {
  const d = new Date(iso);
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
};

const vote_pct = (p) => {
  const total = p.votes_for + p.votes_against + p.votes_abstain;
  return total > 0 ? Math.round((p.votes_for / total) * 100) : 0;
};

// ── Toast component ───────────────────────────────────────────────────────────

const Toast = ({ message, onClose }) => {
  useEffect(() => {
    const t = setTimeout(onClose, 3200);
    return () => clearTimeout(t);
  }, [onClose]);
  return (
    <div className="gov-toast">
      <span style={{ color: T.accent, marginRight: 8 }}>✓</span>
      {message}
    </div>
  );
};

// ── Sub-panels ────────────────────────────────────────────────────────────────

const OverviewStats = ({ approvals, proposals, agents }) => {
  const pending    = approvals.filter(a => a.status === "pending").length;
  const critical   = approvals.filter(a => a.risk === "CRITICAL").length;
  const active_dao = proposals.length;
  const healthy    = agents.filter(a => a.status === "healthy").length;
  const avg_score  = agents.reduce((s, a) => s + (a.status === "healthy" ? 100 : a.status === "warn" ? 60 : 20), 0) / agents.length;

  const stats = [
    { label: "Pending Approvals", value: pending,        sub: `${critical} critical`,        color: critical > 0 ? T.danger : T.accent },
    { label: "Active DAO Proposals", value: active_dao,  sub: "Open for voting",              color: T.accent2 },
    { label: "Agent Health",       value: `${healthy}/${agents.length}`, sub: "Agents operational", color: healthy === agents.length ? T.success : T.warn },
    { label: "System Ethics Score", value: "84.2",       sub: "vs 79.8 last month ↑",        color: T.gold },
    { label: "AIBOM Components",   value: SEED_AIBOM.length, sub: `${SEED_AIBOM.filter(a=>a.status==="review").length} under review`, color: T.accent },
    { label: "Avg Agent Latency",  value: `${Math.round(agents.reduce((s,a)=>s+a.latency_ms,0)/agents.length)}ms`, sub: "p95 across all agents", color: T.text },
  ];

  return (
    <div className="gov-stats">
      {stats.map((s, i) => (
        <div className="gov-stat" key={i} style={{ "--accent-color": s.color }}>
          <div className="gov-stat-label">{s.label}</div>
          <div className="gov-stat-value" style={{ color: s.color }}>{s.value}</div>
          <div className="gov-stat-sub">{s.sub}</div>
        </div>
      ))}
    </div>
  );
};

const HITLPanel = ({ approvals, setApprovals, userRole, onToast, escalationThreshold }) => {
  const handleAction = (id, action) => {
    if (userRole === "viewer") { onToast("Viewers cannot approve or reject items"); return; }
    setApprovals(prev => prev.map(a => a.id === id ? { ...a, status: action } : a));
    onToast(`${action === "approved" ? "✅ Approved" : "🚫 Rejected"}: ${approvals.find(a=>a.id===id)?.title}`);
  };

  const pending = approvals.filter(a => a.status === "pending");
  const escalated = pending.filter(a => {
    const scoreRisk = (100 - a.score) / 100;
    return scoreRisk >= escalationThreshold || a.risk === "CRITICAL";
  });

  return (
    <div className="gov-panel">
      <div className="gov-panel-head">
        <span className="gov-panel-title">⬡ Human-in-the-Loop Approvals</span>
        <span style={{ fontSize: 11, color: T.muted, fontFamily: "JetBrains Mono" }}>
          {pending.length} pending · escalation_threshold={escalationThreshold}
        </span>
      </div>
      <div className="gov-panel-body">
        {escalated.length > 0 && (
          <div className="gov-escalation">
            <span className="gov-escalation-icon">⚡</span>
            <div className="gov-escalation-text">
              <div className="gov-escalation-title">Escalation Required</div>
              <div style={{ fontSize: 12, color: T.muted, marginTop: 2 }}>
                {escalated.length} item(s) exceed escalation threshold — immediate review needed
              </div>
            </div>
          </div>
        )}
        {pending.length === 0 ? (
          <div className="gov-empty">✓ All items reviewed — queue is clear</div>
        ) : (
          pending.map(a => (
            <div className="gov-approval-item" key={a.id}>
              <div>
                <div className="gov-approval-title">{a.title}</div>
                <div className="gov-approval-meta">
                  {a.id} · {a.type} · {a.sector} · {a.qubits} qubits · Score: {a.score} · {fmt_time(a.submitted)}
                </div>
              </div>
              <span className={`gov-risk-badge risk-${a.risk.toLowerCase()}`}>{a.risk}</span>
              <div className="gov-btn-group">
                <button className="gov-btn gov-btn-approve" onClick={() => handleAction(a.id, "approved")}>Approve</button>
                <button className="gov-btn gov-btn-reject"  onClick={() => handleAction(a.id, "rejected")}>Reject</button>
              </div>
            </div>
          ))
        )}

        {approvals.filter(a => a.status !== "pending").length > 0 && (
          <div style={{ marginTop: 16 }}>
            <div style={{ fontSize: 10, color: T.muted, textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: 8 }}>Recently Actioned</div>
            {approvals.filter(a => a.status !== "pending").map(a => (
              <div className="gov-approval-item" key={a.id} style={{ opacity: 0.55 }}>
                <div>
                  <div className="gov-approval-title">{a.title}</div>
                  <div className="gov-approval-meta">{a.id} · {a.sector}</div>
                </div>
                <span style={{
                  fontSize: 11, fontWeight: 700,
                  color: a.status === "approved" ? T.success : T.danger
                }}>{a.status.toUpperCase()}</span>
                <div />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

const DAOPanel = ({ proposals, setProposals, userRole, onToast }) => {
  const handleVote = (id, choice) => {
    if (userRole === "viewer") { onToast("Viewers cannot vote on proposals"); return; }
    setProposals(prev => prev.map(p => {
      if (p.id !== id || p.voted) return p;
      return {
        ...p,
        voted: choice,
        votes_for:     choice === "for"     ? p.votes_for     + 1 : p.votes_for,
        votes_against: choice === "against" ? p.votes_against + 1 : p.votes_against,
        votes_abstain: choice === "abstain" ? p.votes_abstain + 1 : p.votes_abstain,
      };
    }));
    onToast(`Vote recorded: ${choice.toUpperCase()} on proposal ${id}`);
  };

  return (
    <div className="gov-panel">
      <div className="gov-panel-head">
        <span className="gov-panel-title">⬡ DAO Governance Proposals</span>
        <a
          href="https://etherscan.io/address/0x0000000000000000000000000000000000000001"
          target="_blank" rel="noopener noreferrer"
          style={{ fontSize: 11, color: T.muted, fontFamily: "JetBrains Mono", textDecoration: "none" }}
        >
          Contract: 0x0000…0001 ↗
        </a>
      </div>
      <div className="gov-panel-body">
        {proposals.map(p => {
          const total = p.votes_for + p.votes_against + p.votes_abstain;
          const pct   = vote_pct(p);
          const quorum_met = total >= p.quorum;
          return (
            <div className="gov-proposal" key={p.id}>
              <div className="gov-proposal-top">
                <div>
                  <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 4 }}>{p.title}</div>
                  <div style={{ fontSize: 11, color: T.muted }}>{p.description}</div>
                </div>
                <div style={{ textAlign: "right", flexShrink: 0, marginLeft: 16 }}>
                  <div className="gov-proposal-id">{p.id}</div>
                  <div style={{ fontSize: 10, color: T.muted, marginTop: 4 }}>Closes {p.ends}</div>
                  <div style={{ fontSize: 10, color: p.ethics_score >= 70 ? T.success : T.warn, marginTop: 2 }}>
                    Ethics: {p.ethics_score}/100
                  </div>
                </div>
              </div>

              <div className="gov-vote-bar">
                <div className="gov-vote-fill" style={{ width: `${pct}%` }} />
              </div>
              <div className="gov-vote-labels">
                <span>For: {p.votes_for.toLocaleString()} ({pct}%)</span>
                <span className={quorum_met ? "" : "tag-quorum"}>
                  {quorum_met ? `✓ Quorum met (${total.toLocaleString()})` : `Quorum: ${total}/${p.quorum}`}
                </span>
                <span>Against: {p.votes_against.toLocaleString()}</span>
              </div>

              <div className="gov-vote-btns">
                {["for", "against", "abstain"].map(choice => (
                  <button
                    key={choice}
                    className={`gov-vote-btn vote-${choice} ${p.voted ? "voted" : ""}`}
                    onClick={() => handleVote(p.id, choice)}
                    disabled={!!p.voted}
                  >
                    {p.voted === choice ? "✓ " : ""}{choice.charAt(0).toUpperCase() + choice.slice(1)}
                  </button>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

const AgentMonitor = ({ agents }) => (
  <div className="gov-panel">
    <div className="gov-panel-head">
      <span className="gov-panel-title">⬡ AI Agent Health Monitor</span>
      <span style={{ fontSize: 11, color: T.muted, fontFamily: "JetBrains Mono" }}>
        Live · refreshes every 15s
      </span>
    </div>
    <div className="gov-panel-body">
      <div className="gov-agents">
        {agents.map(a => (
          <div className={`gov-agent ${a.status}`} key={a.id}>
            <div className="gov-agent-name">{a.name}</div>
            <div className="gov-agent-status">
              <div className={`agent-dot ${a.status}`} />
              {a.status.toUpperCase()}
            </div>
            <div className="gov-agent-metrics">
              <div className="gov-agent-metric">
                <div className="gov-agent-metric-val">{a.tasks.toLocaleString()}</div>
                Tasks/day
              </div>
              <div className="gov-agent-metric">
                <div className="gov-agent-metric-val">{a.latency_ms}ms</div>
                p95 lat.
              </div>
              <div className="gov-agent-metric">
                <div className="gov-agent-metric-val" style={{ color: a.error_rate > 0.05 ? T.danger : T.success }}>
                  {(a.error_rate * 100).toFixed(1)}%
                </div>
                Error rate
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  </div>
);

const AIBOMPanel = () => (
  <div className="gov-panel">
    <div className="gov-panel-head">
      <span className="gov-panel-title">⬡ AIBOM — AI Bill of Materials</span>
      <button className="gov-btn gov-btn-primary" style={{ fontSize: 11 }}>Export JSON</button>
    </div>
    <div className="gov-panel-body" style={{ overflowX: "auto" }}>
      <table className="gov-aibom-table">
        <thead>
          <tr>
            <th>Component</th>
            <th>Version</th>
            <th>Type</th>
            <th>License</th>
            <th>Ethical Risk</th>
            <th>Approval</th>
          </tr>
        </thead>
        <tbody>
          {SEED_AIBOM.map((c, i) => (
            <tr key={i}>
              <td style={{ fontWeight: 600 }}>{c.component}</td>
              <td>{c.version}</td>
              <td style={{ color: T.muted }}>{c.type}</td>
              <td>{c.license}</td>
              <td>
                <span className={`gov-risk-badge risk-${c.risk}`}>{c.risk}</span>
              </td>
              <td>
                <span className={`aibom-status aibom-${c.status}`}>{c.status}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  </div>
);

// ── Main component ────────────────────────────────────────────────────────────

const PANELS = [
  { id: "overview",  label: "Overview" },
  { id: "hitl",      label: "HITL Approvals" },
  { id: "dao",       label: "DAO Governance" },
  { id: "agents",    label: "Agent Monitor" },
  { id: "aibom",     label: "AIBOM" },
];

/**
 * GovernanceDashboard
 *
 * Props:
 *   userRole           : "admin" | "auditor" | "viewer"  (default "auditor")
 *   escalationThreshold: float 0–1 (default 0.70)
 *   apiBase            : string (default "/api/v1")
 *   onApproval         : callback(id, action) — called when HITL action taken
 */
const GovernanceDashboard = ({
  userRole           = "auditor",
  escalationThreshold = 0.70,
  apiBase            = "/api/v1",
  onApproval,
}) => {
  const [activePanel, setActivePanel] = useState("overview");
  const [approvals,   setApprovals]   = useState(SEED_APPROVALS);
  const [proposals,   setProposals]   = useState(SEED_PROPOSALS);
  const [agents,      setAgents]      = useState(SEED_AGENTS);
  const [toast,       setToast]       = useState(null);
  const [now,         setNow]         = useState(new Date());
  const styleRef = useRef(null);

  // Inject CSS once
  useEffect(() => {
    if (styleRef.current) return;
    const el = document.createElement("style");
    el.textContent = css;
    document.head.appendChild(el);
    styleRef.current = el;
  }, []);

  // Live clock
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  // Simulated agent refresh
  useEffect(() => {
    const t = setInterval(() => {
      setAgents(prev => prev.map(a => ({
        ...a,
        latency_ms: Math.max(5, a.latency_ms + Math.round((Math.random() - 0.5) * 20)),
        tasks: a.tasks + Math.floor(Math.random() * 3),
      })));
    }, 15_000);
    return () => clearInterval(t);
  }, []);

  const showToast = useCallback((msg) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  }, []);

  const handleApproval = useCallback((newApprovals) => {
    setApprovals(newApprovals);
    if (onApproval) {
      const changed = newApprovals.find(a => a.status !== "pending");
      if (changed) onApproval(changed.id, changed.status);
    }
  }, [onApproval]);

  const roleColor = { admin: T.gold, auditor: T.accent, viewer: T.muted }[userRole] || T.muted;

  return (
    <div className="gov-root">
      <header className="gov-header">
        <div className="gov-logo">
          <div className="gov-logo-hex">⬡</div>
          <div>
            <div className="gov-logo-text">AI Governance Council</div>
            <div className="gov-logo-sub">Quantum-Ethical AI Platform · CATERYA Tech</div>
          </div>
        </div>
        <div className="gov-status-bar">
          <div className="gov-status-dot" />
          <span>LIVE</span>
          <span style={{ color: T.muted }}>|</span>
          <span>{now.toUTCString().slice(17, 25)} UTC</span>
          <span style={{ color: T.muted }}>|</span>
          <span style={{ color: roleColor }}>
            {userRole.toUpperCase()}
          </span>
          <span style={{ color: T.muted }}>|</span>
          <span style={{ color: T.muted }}>esc={escalationThreshold}</span>
        </div>
      </header>

      <nav className="gov-nav">
        {PANELS.map(p => (
          <button
            key={p.id}
            className={`gov-nav-btn ${activePanel === p.id ? "active" : ""}`}
            onClick={() => setActivePanel(p.id)}
          >
            {p.label}
            {p.id === "hitl" && approvals.filter(a => a.status === "pending").length > 0 && (
              <span style={{
                marginLeft: 8, background: T.danger, color: "#fff",
                borderRadius: "10px", fontSize: 9, padding: "1px 6px",
                fontFamily: "JetBrains Mono",
              }}>
                {approvals.filter(a => a.status === "pending").length}
              </span>
            )}
          </button>
        ))}
      </nav>

      <main className="gov-main">
        {(activePanel === "overview") && (
          <>
            <OverviewStats approvals={approvals} proposals={proposals} agents={agents} />
            <HITLPanel
              approvals={approvals} setApprovals={handleApproval}
              userRole={userRole} onToast={showToast}
              escalationThreshold={escalationThreshold}
            />
          </>
        )}
        {activePanel === "hitl" && (
          <HITLPanel
            approvals={approvals} setApprovals={handleApproval}
            userRole={userRole} onToast={showToast}
            escalationThreshold={escalationThreshold}
          />
        )}
        {activePanel === "dao" && (
          <DAOPanel
            proposals={proposals} setProposals={setProposals}
            userRole={userRole} onToast={showToast}
          />
        )}
        {activePanel === "agents" && <AgentMonitor agents={agents} />}
        {activePanel === "aibom" && <AIBOMPanel />}
      </main>

      {toast && <Toast message={toast} onClose={() => setToast(null)} />}
    </div>
  );
};

export default GovernanceDashboard;

// ── Convenience wrapper that reads props from env/API ─────────────────────────
export const GovernanceDashboardConnected = ({ apiBase = "/api/v1" }) => {
  const [config, setConfig] = useState({ role: "auditor", threshold: 0.70 });

  useEffect(() => {
    fetch(`${apiBase}/auth/me`)
      .then(r => r.json())
      .then(d => setConfig({ role: d.role || "auditor", threshold: d.escalation_threshold || 0.70 }))
      .catch(() => {});
  }, [apiBase]);

  return (
    <GovernanceDashboard
      userRole={config.role}
      escalationThreshold={config.threshold}
      apiBase={apiBase}
    />
  );
};
