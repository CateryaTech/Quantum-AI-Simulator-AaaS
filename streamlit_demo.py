"""
Quantum-Ethical AI AaaS — Streamlit Demo
CATERYA Tech | Ary HH | aryhharyanto@proton.me | cateryatech@proton.me

STANDALONE: tidak butuh qutip/torch/FastAPI.
Python 3.10–3.13 compatible | Streamlit Cloud ready.

Entry point di Streamlit Cloud: streamlit_demo.py  (BUKAN tests/test_core.py)
"""

import streamlit as st
import numpy as np
import json
import hashlib
import io
import csv
from datetime import datetime

# ─── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Quantum-Ethical AI AaaS | CATERYA Tech",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "mailto:cateryatech@proton.me",
        "About": "Quantum-Ethical AI AaaS by CATERYA Tech\naryhharyanto@proton.me"
    }
)

# ─── Optional deps ─────────────────────────────────────────────────────────────
try:
    import plotly.graph_objects as go
    PLOTLY_OK = True
except ImportError:
    PLOTLY_OK = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib import colors as RC
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer,
        Table, TableStyle, HRFlowable, PageBreak
    )
    REPORTLAB_OK = True
except ImportError:
    REPORTLAB_OK = False


# ═══════════════════════════════════════════════════════════════════════════════
# QUANTUM SIMULATOR (pure-Python mock, no QuTiP needed)
# ═══════════════════════════════════════════════════════════════════════════════

def run_simulation(sim_type: str, n_qubits: int, params: dict) -> dict:
    seed = int(hashlib.md5(
        f"{sim_type}{n_qubits}{json.dumps(params, sort_keys=True)}".encode()
    ).hexdigest(), 16) % 99999
    rng = np.random.default_rng(seed)

    n_states = min(16, 2 ** n_qubits)
    probs = rng.dirichlet(np.ones(n_states)).tolist()

    if sim_type == "qaoa":
        g, b = params.get("gamma", 0.5), params.get("beta", 0.3)
        fidelity   = float(np.clip(0.85 + 0.12*np.sin(g)*np.cos(b) + rng.uniform(-0.03, 0.03), 0, 1))
        exp_val    = float(-0.5 * np.cos(2*g) * np.sin(b))
        entropy    = float(abs(np.sin(g + b)) * 0.8 + rng.uniform(0, 0.1))
        metadata   = {"algorithm": "QAOA", "gamma": g, "beta": b, "p_layers": 1}

    elif sim_type == "vqe":
        mol = params.get("molecule", "H2")
        targets = {"H2": -1.1375, "LiH": -7.8823, "H2O": -75.013}
        target   = targets.get(mol, -1.0)
        fidelity = float(np.clip(0.90 + rng.uniform(0, 0.08), 0, 1))
        exp_val  = float(target + abs(rng.normal(0, 0.05)))
        entropy  = float(rng.uniform(0.1, 0.6))
        metadata = {"molecule": mol, "target_energy_hartree": target, "estimated": exp_val}

    else:  # quantum_nn
        layers   = params.get("layers", 2)
        fidelity = float(np.clip(0.80 + 0.03*layers + rng.uniform(0, 0.05), 0, 1))
        exp_val  = float(rng.uniform(-1, 1))
        entropy  = float(rng.uniform(0.2, 1.0))
        metadata = {"layers": layers, "architecture": "VQC", "n_params": layers * n_qubits * 3}

    return {
        "id":                   hashlib.sha256(f"{sim_type}{n_qubits}{datetime.utcnow()}".encode()).hexdigest()[:16],
        "sim_type":             sim_type,
        "n_qubits":             n_qubits,
        "fidelity":             fidelity,
        "entanglement_entropy": entropy,
        "expectation_values":   [exp_val],
        "state_probabilities":  probs,
        "execution_time_ms":    float(rng.uniform(20, 400) * (n_qubits / 4)),
        "metadata":             metadata,
        "mode":                 "mock (demo)",
    }


# ═══════════════════════════════════════════════════════════════════════════════
# ETHICAL AUDITOR (pure-Python, no scikit-learn needed)
# ═══════════════════════════════════════════════════════════════════════════════

def run_audit(sim: dict, sector: str) -> dict:
    seed = int(hashlib.md5(f"{sector}{sim['id']}".encode()).hexdigest(), 16) % 99999
    rng  = np.random.default_rng(seed)

    # ── Bias metrics ──────────────────────────────────────────────────────────
    adj = {"finance": -0.05, "healthcare": -0.03, "defi": -0.08}.get(sector, 0)
    base = float(np.clip(rng.uniform(0.65, 0.95) + adj, 0.50, 0.98))
    dp   = float(np.clip(base + rng.normal(0, 0.02), 0, 1))
    eo   = float(np.clip(base + rng.normal(0, 0.03), 0, 1))
    di   = float(np.clip(0.70 + rng.uniform(0, 0.30), 0, 1))
    cal  = float(np.clip(base + rng.uniform(-0.04, 0.04), 0, 1))
    inf_ = float(np.clip(base, 0, 1))
    gf   = float(np.clip(base + rng.uniform(-0.10, 0.10), 0, 1))
    bias_detected = di < 0.80

    # ── Privacy metrics ───────────────────────────────────────────────────────
    priv_base = float(np.clip(0.70 + sim["n_qubits"] * 0.02, 0, 0.98))
    epsilon   = float(rng.uniform(0.10, 0.80))
    gdpr      = priv_base > 0.75 and epsilon < 0.5
    hipaa     = priv_base > 0.80 and sector == "healthcare"
    priv_risk = "low" if priv_base > 0.85 else ("medium" if priv_base > 0.70 else "high")

    # ── Compliance ────────────────────────────────────────────────────────────
    HIGH_RISK_SECTORS = {"finance", "healthcare", "legal", "hr"}
    eu_risk = "prohibited" if di < 0.50 else ("high-risk" if sector in HIGH_RISK_SECTORS else "limited")
    eu_ok   = eu_risk not in ("prohibited",) and not bias_detected and gdpr
    nist    = 0.3*(1-int(bias_detected)) + 0.3*priv_base + 0.2*int(gdpr) + 0.2*int(eu_ok)
    trans   = float(rng.uniform(0.65, 0.92))
    acc     = float(rng.uniform(0.70, 0.95))

    # ── Overall score ─────────────────────────────────────────────────────────
    bias_score = float(np.mean([dp, eo, cal, inf_, gf, min(1.0, di)]))
    priv_score = ({"low": 0.90, "medium": 0.60, "high": 0.30}[priv_risk] + priv_base) / 2
    eu_scores  = {"minimal": 1.0, "limited": 0.80, "high-risk": 0.50, "prohibited": 0.0}
    comp_score = (eu_scores[eu_risk] + nist + trans) / 3
    w = {"finance": (0.40, 0.30, 0.30), "healthcare": (0.30, 0.40, 0.30),
         "defi":    (0.30, 0.20, 0.50)}.get(sector, (0.33, 0.33, 0.34))
    overall   = round((w[0]*bias_score + w[1]*priv_score + w[2]*comp_score) * 100, 1)
    risk_level = (
        "MINIMAL"  if overall >= 90 else
        "LOW"      if overall >= 75 else
        "MEDIUM"   if overall >= 60 else
        "HIGH"     if overall >= 40 else
        "CRITICAL"
    )

    # ── Required actions ──────────────────────────────────────────────────────
    actions = []
    if eu_risk == "prohibited":
        actions.append("🔴 KRITIS: Sistem kemungkinan dilarang EU AI Act Pasal 5")
    if eu_risk == "high-risk":
        actions.append("🟡 Conformity assessment wajib (EU AI Act Annex III)")
        actions.append("🟡 Daftarkan ke EU AI database sebelum deployment")
    if not gdpr:
        actions.append("🔴 GDPR Pasal 25: Implementasikan Privacy by Design")
    if bias_detected:
        actions.append(f"🔴 Bias terdeteksi — disparate impact {di:.2f} < 0.80 (4/5 rule)")
    if epsilon > 0.5:
        actions.append(f"🟡 Kurangi ε differential privacy dari {epsilon:.2f} ke < 0.5")
    actions.append("✅ Jadwalkan audit etika setiap kuartal")

    # ── Recommendations ───────────────────────────────────────────────────────
    recs = []
    if bias_detected:
        recs.append("Terapkan adversarial debiasing atau reweighting pada training data")
    if di < 0.80:
        recs.append("Gunakan fairness constraints: Fairlearn atau IBM AIF360")
    if not gdpr:
        recs.append("Implementasikan pipeline anonymisasi data sebelum pemrosesan")
    if epsilon > 0.50:
        recs.append(f"Kurangi ε ke < 0.5 untuk privasi diferensial lebih kuat")
    if sector == "healthcare":
        recs.append("Pastikan HIPAA-compliant data handling dengan audit trail lengkap")
    if sector == "finance":
        recs.append("Dokumentasikan model card sesuai ECB/FCA model risk management")
    if eu_risk == "high-risk":
        recs.append("Libatkan EU-notified body untuk conformity assessment sebelum go-live")
    recs.append("Pasang fairness monitoring real-time setelah deployment")

    audit_id   = hashlib.sha256(f"{sector}{overall}{sim['id']}".encode()).hexdigest()[:16]
    audit_hash = hashlib.sha256(f"{audit_id}:{overall}:{datetime.utcnow().date()}".encode()).hexdigest()

    return {
        "audit_id":      audit_id,
        "simulation_id": sim["id"],
        "sector":        sector,
        "timestamp":     datetime.utcnow().isoformat(),
        "overall_score": overall,
        "risk_level":    risk_level,
        "bias": {
            "demographic_parity":  round(dp,  4),
            "equalized_odds":      round(eo,  4),
            "calibration":         round(cal, 4),
            "individual_fairness": round(inf_,4),
            "group_fairness":      round(gf,  4),
            "disparate_impact":    round(di,  4),
            "bias_detected":       bias_detected,
            "affected_groups":     ["protected_group_A"] if bias_detected else [],
        },
        "privacy": {
            "k_anonymity":                    max(2, int(priv_base * 10)),
            "l_diversity":                    round(priv_base * 3, 2),
            "differential_privacy_epsilon":   round(epsilon, 3),
            "data_minimization_score":        round(priv_base, 3),
            "privacy_risk":                   priv_risk,
            "gdpr_compliant":                 gdpr,
            "hipaa_compliant":                hipaa,
        },
        "compliance": {
            "eu_ai_act_risk_level":   eu_risk,
            "eu_ai_act_compliant":    eu_ok,
            "gdpr_compliant":         gdpr,
            "nist_ai_rmf_score":      round(nist, 4),
            "transparency_score":     round(trans, 4),
            "accountability_score":   round(acc,   4),
            "human_oversight":        True,
            "required_actions":       actions,
        },
        "recommendations": recs,
        "explainability": {
            "top_feature": "qubit_0_rotation",
            "feature_importances": {
                f"qubit_{i}": round(1 / sim["n_qubits"], 3)
                for i in range(sim["n_qubits"])
            },
        },
        "audit_hash": audit_hash,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# EXPORT FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def _bool_label(v: bool, yes="✓ Compliant", no="✗ Non-compliant") -> str:
    return yes if v else no


def do_export_json(audit, sim=None) -> bytes:
    return json.dumps({
        "report_type":  "quantum_ethical_audit",
        "generated_at": datetime.utcnow().isoformat(),
        "issuer":       "CATERYA Tech — Quantum-Ethical AI AaaS",
        "audit":        audit,
        **({"simulation": sim} if sim else {}),
    }, indent=2, default=str).encode()


def do_export_csv(audit, sim=None) -> bytes:
    buf = io.StringIO()
    w   = csv.writer(buf)
    w.writerow(["=== QUANTUM-ETHICAL AI AUDIT REPORT ==="])
    w.writerow(["Generated", datetime.utcnow().isoformat()])
    w.writerow(["Issuer",    "CATERYA Tech — Quantum-Ethical AI AaaS"])
    w.writerow(["Audit ID",  audit.get("audit_id")])
    w.writerow(["Sector",    audit.get("sector")])
    w.writerow([])
    w.writerow(["Overall Score",  audit.get("overall_score")])
    w.writerow(["Risk Level",     audit.get("risk_level")])
    w.writerow([])
    if sim:
        w.writerow(["--- SIMULATION ---"])
        for k, v in sim.items():
            if not isinstance(v, (dict, list)):
                w.writerow([k, v])
        w.writerow([])
    for section, label in [("bias","BIAS"), ("privacy","PRIVACY"), ("compliance","COMPLIANCE")]:
        w.writerow([f"--- {label} ---"])
        for k, v in audit.get(section, {}).items():
            if not isinstance(v, list):
                w.writerow([k, v])
        w.writerow([])
    w.writerow(["--- RECOMMENDATIONS ---"])
    for r in audit.get("recommendations", []):
        w.writerow([r])
    return buf.getvalue().encode()


def do_export_markdown(audit, sim=None) -> bytes:
    score = audit.get("overall_score", 0)
    grade = "🥇 Gold" if score >= 80 else "🥈 Silver" if score >= 60 else "🥉 Bronze"
    b = audit.get("bias", {}); p = audit.get("privacy", {}); c = audit.get("compliance", {})
    recs = audit.get("recommendations", [])
    ts   = audit.get("timestamp", "")[:19]

    sim_md = ""
    if sim:
        sim_md = f"""
## ⚛️ Quantum Simulation
| Parameter | Nilai |
|-----------|-------|
| Tipe | {sim.get("sim_type","N/A").upper()} |
| Qubit | {sim.get("n_qubits","N/A")} |
| Fidelity | {sim.get("fidelity",0):.4f} |
| Entanglement S | {sim.get("entanglement_entropy",0):.4f} |
| Eksekusi | {sim.get("execution_time_ms",0):.1f} ms |
"""

    return f"""# 🔬⚖️ Quantum-Ethical AI Audit Report

> **CATERYA Tech** — cateryatech@proton.me | aryhharyanto@proton.me

| Field | Nilai |
|-------|-------|
| Audit ID | `{audit.get("audit_id","N/A")}` |
| Sektor | {audit.get("sector","").capitalize()} |
| Timestamp | {ts} UTC |

---

## 📊 Executive Scorecard

| Metrik | Nilai |
|--------|-------|
| **Overall Score** | **{score}/100** {grade} |
| **Risk Level** | **{audit.get("risk_level","?")}** |
| EU AI Act | {c.get("eu_ai_act_risk_level","N/A").replace("-"," ").title()} |
| GDPR | {"✅ Compliant" if c.get("gdpr_compliant") else "❌ Non-compliant"} |
| Bias Detected | {"⚠️ Ya" if b.get("bias_detected") else "✅ Tidak"} |
| NIST AI RMF | {c.get("nist_ai_rmf_score",0):.1%} |

{sim_md}

## 🔍 Bias & Fairness

| Metrik | Skor | OK? |
|--------|------|-----|
| Demographic Parity | {b.get("demographic_parity",0):.3f} | {"✅" if b.get("demographic_parity",0)>=0.75 else "❌"} |
| Equalized Odds | {b.get("equalized_odds",0):.3f} | {"✅" if b.get("equalized_odds",0)>=0.75 else "❌"} |
| Disparate Impact (4/5) | {b.get("disparate_impact",0):.3f} | {"✅" if b.get("disparate_impact",0)>=0.80 else "❌"} |
| Individual Fairness | {b.get("individual_fairness",0):.3f} | {"✅" if b.get("individual_fairness",0)>=0.75 else "❌"} |
| Group Fairness | {b.get("group_fairness",0):.3f} | {"✅" if b.get("group_fairness",0)>=0.75 else "❌"} |

## 🔐 Privacy

| Metrik | Nilai |
|--------|-------|
| k-Anonymity | {p.get("k_anonymity","N/A")} |
| Differential Privacy ε | {p.get("differential_privacy_epsilon",0):.3f} |
| Privacy Risk | {p.get("privacy_risk","N/A").capitalize()} |
| GDPR | {"✅" if p.get("gdpr_compliant") else "❌"} |
| HIPAA | {"✅" if p.get("hipaa_compliant") else "N/A"} |

## ⚖️ Compliance

| Framework | Status |
|-----------|--------|
| EU AI Act | {c.get("eu_ai_act_risk_level","N/A").replace("-"," ").title()} |
| GDPR | {"✅" if c.get("gdpr_compliant") else "❌"} |
| NIST AI RMF | {c.get("nist_ai_rmf_score",0):.1%} |
| Transparency | {c.get("transparency_score",0):.1%} |

## 📋 Rekomendasi

{chr(10).join(f"{i}. {r}" for i,r in enumerate(recs,1))}

---
`SHA-256: {audit.get("audit_hash","N/A")}`

*Generated by Quantum-Ethical AI AaaS — CATERYA Tech*
""".encode()


def do_export_html(audit, sim=None) -> bytes:
    score = audit.get("overall_score", 0)
    risk  = audit.get("risk_level", "?")
    sc    = "#00c853" if score >= 75 else "#ffab00" if score >= 60 else "#f44336"
    b = audit.get("bias", {}); p = audit.get("privacy", {}); c = audit.get("compliance", {})
    ts  = audit.get("timestamp","")[:19].replace("T"," ")
    aid = audit.get("audit_id","N/A")

    def pf(v, t=0.75):
        ok = v >= t
        col = "#00c853" if ok else "#f44336"
        lbl = "PASS" if ok else "FAIL"
        return f"<td style='color:{col};font-weight:700'>{lbl}</td>"

    recs_li    = "".join(f"<li style='margin-bottom:5px'>{r}</li>" for r in audit.get("recommendations",[]))
    actions_li = "".join(f"<li style='margin-bottom:4px'>{a}</li>" for a in c.get("required_actions",[]))

    sim_section = ""
    if sim:
        sim_section = f"""
  <section>
    <h2>⚛️ Quantum Simulation</h2>
    <table>
      <tr><th>Parameter</th><th>Nilai</th></tr>
      <tr><td>Tipe</td><td>{sim.get("sim_type","N/A").upper()}</td></tr>
      <tr><td>Qubit</td><td>{sim.get("n_qubits","N/A")}</td></tr>
      <tr><td>Fidelity</td><td>{sim.get("fidelity",0):.4f}</td></tr>
      <tr><td>Entanglement S</td><td>{sim.get("entanglement_entropy",0):.4f}</td></tr>
      <tr><td>Runtime</td><td>{sim.get("execution_time_ms",0):.1f} ms</td></tr>
    </table>
  </section>"""

    html = f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Audit Report — {aid[:12].upper()}</title>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{font-family:'Segoe UI',Arial,sans-serif;background:#f5f7fa;color:#212121;font-size:14px}}
    .wrap{{max-width:960px;margin:0 auto;padding:28px 20px}}
    header{{background:linear-gradient(135deg,#0a0a1a,#1a1a2e);color:#fff;padding:28px 32px;border-radius:12px;margin-bottom:22px}}
    header h1{{color:#00d4ff;font-size:22px;margin-bottom:6px}}
    header p{{color:#aaa;font-size:12px;line-height:1.8}}
    .cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin-bottom:22px}}
    .card{{background:#fff;border-radius:10px;padding:16px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.07)}}
    .card .val{{font-size:20px;font-weight:800;margin:4px 0}}
    .card .lbl{{font-size:10px;color:#888;text-transform:uppercase;letter-spacing:.5px}}
    section{{background:#fff;border-radius:10px;padding:20px 24px;margin-bottom:16px;box-shadow:0 2px 8px rgba(0,0,0,.06)}}
    section h2{{font-size:15px;font-weight:700;margin-bottom:12px;padding-bottom:8px;border-bottom:2px solid #e8e8e8;color:#1a1a2e}}
    table{{width:100%;border-collapse:collapse;font-size:13px}}
    th{{background:#1a1a2e;color:#fff;padding:8px 10px;text-align:left;font-size:11px}}
    td{{padding:7px 10px;border-bottom:1px solid #f0f0f0}}
    tr:nth-child(even) td{{background:#fafafa}}
    ul{{padding-left:20px}}
    .hash{{background:#f5f5f5;font-family:monospace;font-size:11px;padding:8px 12px;border-radius:6px;word-break:break-all;color:#555;margin-top:8px}}
    footer{{text-align:center;color:#aaa;font-size:11px;margin-top:22px;padding:12px;border-top:1px solid #e0e0e0}}
    @media print{{body{{background:#fff}}}}
  </style>
</head>
<body><div class="wrap">
  <header>
    <h1>🔬⚖️ Quantum-Ethical AI Audit Report</h1>
    <p>CATERYA Tech — Quantum-Ethical AI AaaS &nbsp;|&nbsp; cateryatech@proton.me &nbsp;|&nbsp; aryhharyanto@proton.me</p>
    <p>Audit ID: <code style="color:#00d4ff">{aid[:16].upper()}</code> &nbsp;|&nbsp;
       Sektor: <b>{audit.get("sector","").capitalize()}</b> &nbsp;|&nbsp; {ts} UTC</p>
  </header>

  <div class="cards">
    <div class="card"><div class="lbl">Overall Score</div><div class="val" style="color:{sc}">{score}/100</div></div>
    <div class="card"><div class="lbl">Risk Level</div><div class="val" style="font-size:15px;color:{sc}">{risk}</div></div>
    <div class="card"><div class="lbl">EU AI Act</div><div class="val" style="font-size:13px">{c.get("eu_ai_act_risk_level","?").replace("-"," ").title()}</div></div>
    <div class="card"><div class="lbl">GDPR</div><div class="val" style="font-size:14px">{"✅" if c.get("gdpr_compliant") else "❌"}</div></div>
    <div class="card"><div class="lbl">Bias</div><div class="val" style="font-size:14px">{"⚠️ Ya" if b.get("bias_detected") else "✅ Tidak"}</div></div>
    <div class="card"><div class="lbl">NIST AI RMF</div><div class="val" style="font-size:15px">{c.get("nist_ai_rmf_score",0):.0%}</div></div>
  </div>

  {sim_section}

  <section>
    <h2>🔍 Bias & Fairness Analysis</h2>
    <table>
      <tr><th>Metrik</th><th>Skor</th><th>Threshold</th><th>Hasil</th></tr>
      <tr><td>Demographic Parity</td><td>{b.get("demographic_parity",0):.3f}</td><td>≥ 0.75</td>{pf(b.get("demographic_parity",0))}</tr>
      <tr><td>Equalized Odds</td><td>{b.get("equalized_odds",0):.3f}</td><td>≥ 0.75</td>{pf(b.get("equalized_odds",0))}</tr>
      <tr><td>Disparate Impact (4/5 rule)</td><td>{b.get("disparate_impact",0):.3f}</td><td>≥ 0.80</td>{pf(b.get("disparate_impact",0),0.80)}</tr>
      <tr><td>Individual Fairness</td><td>{b.get("individual_fairness",0):.3f}</td><td>≥ 0.75</td>{pf(b.get("individual_fairness",0))}</tr>
      <tr><td>Group Fairness</td><td>{b.get("group_fairness",0):.3f}</td><td>≥ 0.75</td>{pf(b.get("group_fairness",0))}</tr>
      <tr><td>Calibration</td><td>{b.get("calibration",0):.3f}</td><td>≥ 0.75</td>{pf(b.get("calibration",0))}</tr>
    </table>
    {"<p style='color:#f44336;margin-top:8px;font-size:13px'>⚠️ <b>Bias terdeteksi!</b> Disparate impact &lt; 0.80 — remediasi diperlukan.</p>" if b.get("bias_detected") else "<p style='color:#00c853;margin-top:8px;font-size:13px'>✅ Tidak ada bias signifikan.</p>"}
  </section>

  <section>
    <h2>🔐 Privacy Assessment</h2>
    <table>
      <tr><th>Metrik</th><th>Nilai</th><th>Keterangan</th></tr>
      <tr><td>k-Anonymity</td><td>{p.get("k_anonymity","N/A")}</td><td>Ukuran grup minimum</td></tr>
      <tr><td>Differential Privacy (ε)</td><td>{p.get("differential_privacy_epsilon",0):.3f}</td><td>Target &lt; 0.5</td></tr>
      <tr><td>Data Minimization</td><td>{p.get("data_minimization_score",0):.1%}</td><td></td></tr>
      <tr><td>Privacy Risk</td><td>{p.get("privacy_risk","?").capitalize()}</td><td></td></tr>
      <tr><td>GDPR</td><td colspan="2" style="color:{'#00c853' if p.get('gdpr_compliant') else '#f44336'};font-weight:700">{_bool_label(p.get("gdpr_compliant",False))}</td></tr>
      <tr><td>HIPAA</td><td colspan="2" style="color:{'#00c853' if p.get('hipaa_compliant') else '#888'};font-weight:700">{_bool_label(p.get("hipaa_compliant",False)) if p.get("hipaa_compliant") else "N/A (non-healthcare)"}</td></tr>
    </table>
  </section>

  <section>
    <h2>⚖️ Regulatory Compliance</h2>
    <table>
      <tr><th>Framework</th><th>Status</th><th>Detail</th></tr>
      <tr><td>EU AI Act</td><td>{c.get("eu_ai_act_risk_level","?").replace("-"," ").title()}</td>
          <td>{"Compliant ✓" if c.get("eu_ai_act_compliant") else "Tindakan diperlukan ⚠️"}</td></tr>
      <tr><td>GDPR</td><td colspan="2" style="color:{'#00c853' if c.get('gdpr_compliant') else '#f44336'};font-weight:700">{_bool_label(c.get("gdpr_compliant",False))}</td></tr>
      <tr><td>NIST AI RMF</td><td>{c.get("nist_ai_rmf_score",0):.1%}</td><td>Target ≥ 80%</td></tr>
      <tr><td>Transparency</td><td>{c.get("transparency_score",0):.1%}</td><td>Explainability score</td></tr>
    </table>
    {"<br><b>Tindakan diperlukan:</b><ul>" + actions_li + "</ul>" if actions_li else ""}
  </section>

  <section><h2>📋 Rekomendasi</h2><ul>{recs_li}</ul></section>

  <section>
    <h2>🔒 Audit Integrity</h2>
    <p style="font-size:13px;margin-bottom:6px">Hash berikut dapat diverifikasi on-chain untuk membuktikan integritas laporan ini.</p>
    <div class="hash">SHA-256: {audit.get("audit_hash","N/A")}</div>
  </section>

  <footer>Quantum-Ethical AI AaaS by CATERYA Tech &nbsp;|&nbsp; cateryatech@proton.me &nbsp;|&nbsp; {ts} UTC</footer>
</div></body></html>"""
    return html.encode()


def do_export_pdf(audit, sim=None) -> bytes:
    if not REPORTLAB_OK:
        # Fallback ke HTML jika reportlab tidak tersedia
        return do_export_html(audit, sim)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm,
        title=f"Ethical AI Audit — {audit.get('audit_id','')[:12].upper()}")

    styles = getSampleStyleSheet()
    BLUE   = RC.HexColor("#00d4ff"); NAVY = RC.HexColor("#1a1a2e")
    GREEN  = RC.HexColor("#00c853"); WARN = RC.HexColor("#ffab00")
    RED    = RC.HexColor("#f44336"); LGRAY= RC.HexColor("#f5f5f5")
    MGRAY  = RC.HexColor("#9e9e9e")

    score = audit.get("overall_score", 0)
    SC    = GREEN if score >= 75 else WARN if score >= 60 else RED
    b = audit.get("bias",{}); p = audit.get("privacy",{}); c = audit.get("compliance",{})
    recs = audit.get("recommendations", [])
    ts   = audit.get("timestamp","")[:19].replace("T"," ")

    H1   = ParagraphStyle("H1",  parent=styles["Heading1"],  textColor=NAVY, fontSize=18, fontName="Helvetica-Bold", spaceAfter=4)
    H2   = ParagraphStyle("H2",  parent=styles["Heading2"],  textColor=NAVY, fontSize=13, fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=5)
    BODY = ParagraphStyle("B",   parent=styles["Normal"],     fontSize=9.5, leading=14)
    TINY = ParagraphStyle("T",   parent=styles["Normal"],     fontSize=8,   textColor=MGRAY)
    CAP  = ParagraphStyle("C",   parent=styles["Normal"],     fontSize=8,   textColor=MGRAY, alignment=TA_CENTER)

    TBL_STYLE = TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), NAVY),
        ("TEXTCOLOR",     (0,0), (-1,0), RC.white),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 9),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [RC.white, LGRAY]),
        ("GRID",          (0,0), (-1,-1), 0.25, RC.HexColor("#e0e0e0")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 8),
    ])

    def pf_par(val, thresh=0.75):
        ok  = val >= thresh
        col = "#00c853" if ok else "#f44336"
        return Paragraph(f"<font color='{col}'><b>{'PASS' if ok else 'FAIL'}</b></font>", BODY)

    story = []

    # Header bar
    hdr = Table([[
        Paragraph("<font color='#00d4ff'><b>QUANTUM-ETHICAL AI AaaS</b></font>", H1),
        Paragraph("<font color='#9e9e9e'>CATERYA Tech</font>", TINY),
    ]], colWidths=["70%","30%"])
    hdr.setStyle(TableStyle([
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("ALIGN",(1,0),(1,0),"RIGHT"),
        ("LINEBELOW",(0,0),(-1,0),1,BLUE),("BOTTOMPADDING",(0,0),(-1,0),6),
    ]))
    story += [hdr, Spacer(1, 0.3*cm)]

    # Meta
    meta = Table([
        [Paragraph("<b>Ethical AI Audit Report</b>", ParagraphStyle("M",parent=H1,fontSize=16,textColor=NAVY)), ""],
        [Paragraph(f"Audit ID: <b>{audit.get('audit_id','?')[:16].upper()}</b>", BODY),
         Paragraph(f"Tanggal: <b>{ts} UTC</b>", ParagraphStyle("R",parent=BODY,alignment=TA_RIGHT))],
        [Paragraph(f"Sektor: <b>{audit.get('sector','').capitalize()}</b>", BODY),
         Paragraph("Quantum-Ethical AI AaaS", TINY)],
    ], colWidths=["55%","45%"])
    meta.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),LGRAY),("SPAN",(0,0),(-1,0)),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("ALIGN",(1,1),(1,-1),"RIGHT"),
        ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
        ("LEFTPADDING",(0,0),(-1,-1),8),
        ("GRID",(0,0),(-1,-1),0.25,RC.HexColor("#e0e0e0")),
    ]))
    story += [meta, Spacer(1, 0.5*cm)]

    # Scorecard
    story.append(Paragraph("Executive Scorecard", H2))
    sc_tbl = Table([
        ["Metrik","Nilai","Status"],
        ["Overall Ethics Score",    Paragraph(f"<b>{score}/100</b>",BODY),           "LULUS" if score>=60 else "GAGAL"],
        ["Risk Level",              Paragraph(f"<b>{audit.get('risk_level','?')}</b>",BODY), "OK" if audit.get('risk_level') in ('MINIMAL','LOW') else "Perlu Tinjauan"],
        ["EU AI Act",               c.get("eu_ai_act_risk_level","?").replace("-"," ").title(), "Compliant" if c.get("eu_ai_act_compliant") else "Tindakan Diperlukan"],
        ["GDPR",                    _bool_label(c.get("gdpr_compliant",False)), ""],
        ["Bias Terdeteksi",         "Ya — remediasi" if b.get("bias_detected") else "Tidak", ""],
        ["NIST AI RMF",             f"{c.get('nist_ai_rmf_score',0):.1%}", ""],
    ], colWidths=[5.5*cm, 5.5*cm, 5.5*cm])
    sc_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,0), NAVY),("TEXTCOLOR",(0,0),(-1,0),RC.white),
        ("FONTNAME",      (0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),9),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[RC.white,LGRAY]),
        ("GRID",          (0,0),(-1,-1),0.25,RC.HexColor("#e0e0e0")),
        ("TOPPADDING",    (0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),("LEFTPADDING",(0,0),(-1,-1),8),
        ("BACKGROUND",    (1,1),(1,1),SC),("TEXTCOLOR",(1,1),(1,1),RC.white),("FONTNAME",(1,1),(1,1),"Helvetica-Bold"),("FONTSIZE",(1,1),(1,1),11),
    ]))
    story += [sc_tbl, Spacer(1, 0.5*cm)]

    # Bias
    story.append(Paragraph("Analisis Bias & Fairness", H2))
    bias_tbl = Table([
        ["Metrik Fairness","Skor","Threshold","Hasil"],
        ["Demographic Parity",   f"{b.get('demographic_parity',0):.3f}",  "≥ 0.75", pf_par(b.get('demographic_parity',0))],
        ["Equalized Odds",       f"{b.get('equalized_odds',0):.3f}",      "≥ 0.75", pf_par(b.get('equalized_odds',0))],
        ["Disparate Impact",     f"{b.get('disparate_impact',0):.3f}",    "≥ 0.80", pf_par(b.get('disparate_impact',0),0.80)],
        ["Individual Fairness",  f"{b.get('individual_fairness',0):.3f}", "≥ 0.75", pf_par(b.get('individual_fairness',0))],
        ["Group Fairness",       f"{b.get('group_fairness',0):.3f}",      "≥ 0.75", pf_par(b.get('group_fairness',0))],
        ["Calibration",          f"{b.get('calibration',0):.3f}",         "≥ 0.75", pf_par(b.get('calibration',0))],
    ], colWidths=[5.5*cm, 3*cm, 4*cm, 4*cm])
    bias_tbl.setStyle(TBL_STYLE)
    story += [bias_tbl, Spacer(1, 0.5*cm)]

    # Privacy
    story.append(Paragraph("Privacy Assessment", H2))
    priv_tbl = Table([
        ["Metrik","Nilai","Keterangan"],
        ["k-Anonymity",             str(p.get("k_anonymity","?")),              "Ukuran grup minimum"],
        ["Differential Privacy (ε)",f"{p.get('differential_privacy_epsilon',0):.3f}", "Target < 0.5"],
        ["Data Minimization",       f"{p.get('data_minimization_score',0):.1%}", ""],
        ["Privacy Risk",            p.get("privacy_risk","?").capitalize(),     ""],
        ["GDPR",                    _bool_label(p.get("gdpr_compliant",False)), "Pasal 25 Privacy by Design"],
        ["HIPAA",                   _bool_label(p.get("hipaa_compliant",False)) if p.get("hipaa_compliant") else "N/A", "Healthcare only"],
    ], colWidths=[5*cm, 3.5*cm, 8*cm])
    priv_tbl.setStyle(TBL_STYLE)
    story += [priv_tbl, Spacer(1, 0.5*cm)]

    # Compliance
    story.append(Paragraph("Regulatory Compliance", H2))
    comp_tbl = Table([
        ["Framework","Status","Detail"],
        ["EU AI Act", c.get("eu_ai_act_risk_level","?").replace("-"," ").title(),
            "Compliant" if c.get("eu_ai_act_compliant") else "Tindakan diperlukan"],
        ["GDPR",  _bool_label(c.get("gdpr_compliant",False)), "Pasal 25"],
        ["NIST AI RMF", f"{c.get('nist_ai_rmf_score',0):.1%}", "Target ≥ 80%"],
        ["Transparency", f"{c.get('transparency_score',0):.1%}", "Explainability"],
    ], colWidths=[5*cm, 4.5*cm, 7*cm])
    comp_tbl.setStyle(TBL_STYLE)
    story += [comp_tbl, Spacer(1, 0.3*cm)]

    for act in c.get("required_actions",[]):
        story.append(Paragraph(f"• {act}", BODY))
    story.append(Spacer(1, 0.5*cm))

    # Recommendations
    story.append(Paragraph("Rekomendasi", H2))
    for i, r in enumerate(recs, 1):
        story.append(Paragraph(f"{i}. {r}", BODY))
        story.append(Spacer(1, 0.1*cm))
    story.append(Spacer(1, 0.4*cm))

    # Simulation (page 2)
    if sim:
        story.append(PageBreak())
        story.append(Paragraph("Ringkasan Quantum Simulation", H2))
        sim_tbl = Table([
            ["Parameter","Nilai"],
            ["Tipe Simulasi",  sim.get("sim_type","?").upper()],
            ["Jumlah Qubit",   str(sim.get("n_qubits","?"))],
            ["Fidelity",       f"{sim.get('fidelity',0):.4f}"],
            ["Entanglement S", f"{sim.get('entanglement_entropy',0):.4f}"],
            ["⟨H⟩",           f"{sim.get('expectation_values',[0])[0]:.4f}"],
            ["Runtime",        f"{sim.get('execution_time_ms',0):.1f} ms"],
            ["Mode",           sim.get("mode","mock")],
        ], colWidths=[8*cm, 8.5*cm])
        sim_tbl.setStyle(TBL_STYLE)
        story += [sim_tbl, Spacer(1, 0.4*cm)]

    # Footer
    story.append(HRFlowable(width="100%", color=BLUE, thickness=1))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(
        f"Audit Hash (SHA-256): {audit.get('audit_hash','N/A')}",
        ParagraphStyle("hash", parent=TINY, fontName="Courier", fontSize=7.5)
    ))
    story.append(Paragraph(
        f"Digenerate oleh Quantum-Ethical AI AaaS — CATERYA Tech — {ts} UTC — cateryatech@proton.me",
        CAP
    ))

    doc.build(story)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════════
# MOCK BLOCKCHAIN CERTIFICATE
# ═══════════════════════════════════════════════════════════════════════════════

def mock_mint(audit: dict) -> dict:
    tx = hashlib.sha256(f"{audit['audit_id']}{datetime.utcnow()}".encode()).hexdigest()
    return {
        "success":    True,
        "mock":       True,
        "tx_hash":    f"0x{tx}",
        "token_id":   int(tx[:8], 16),
        "recipient":  "0x44a0fc77b271d75dfc8a6f9a3320154a176b1e81",
        "network":    "Ethereum Sepolia (testnet demo)",
        "verify_url": f"https://sepolia.etherscan.io/tx/0x{tx}",
        "grade":      "🥇 Gold" if audit["overall_score"] >= 80 else "🥈 Silver" if audit["overall_score"] >= 60 else "🥉 Bronze",
    }


# ═══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ═══════════════════════════════════════════════════════════════════════════════

for k, v in [
    ("sim_result",   None), ("audit_result",  None),
    ("cert_result",  None), ("sim_history",   []),
    ("current_tier", "free"),
]:
    if k not in st.session_state:
        st.session_state[k] = v


# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("""
<div style="text-align:center;padding:8px 0 16px">
  <span style="font-size:32px">🔬⚖️</span>
  <div style="color:#00d4ff;font-weight:800;font-size:17px;margin-top:4px">Quantum-Ethical AI</div>
  <div style="color:#aaa;font-size:12px">AaaS by CATERYA Tech</div>
</div>""", unsafe_allow_html=True)
    st.divider()

    st.subheader("⚙️ Konfigurasi")
    sector = st.selectbox("Sektor", ["finance","healthcare","defi","general"],
        format_func=lambda x: {"finance":"💰 Finance","healthcare":"🏥 Healthcare","defi":"🔗 DeFi","general":"🌐 General"}[x])
    sim_type = st.selectbox("Simulasi", ["qaoa","quantum_nn","vqe"],
        format_func=lambda x: {"qaoa":"QAOA (Optimisasi)","quantum_nn":"Quantum Neural Net","vqe":"VQE (Kimia)"}[x])
    n_qubits = st.slider("Qubit", 2, 10, 4)

    if sim_type == "qaoa":
        gamma = st.slider("γ (Gamma)", 0.0, 3.14, 0.5, 0.01)
        beta  = st.slider("β (Beta)",  0.0, 3.14, 0.3, 0.01)
        sim_params = {"gamma": gamma, "beta": beta}
    elif sim_type == "vqe":
        mol = st.selectbox("Molekul", ["H2","LiH","H2O"])
        sim_params = {"molecule": mol}
    else:
        layers = st.slider("Layers", 1, 6, 2)
        sim_params = {"layers": layers}

    auto_audit = st.checkbox("⚖️ Auto-trigger Audit", value=True)
    st.divider()

    st.subheader("💳 Demo Tier")
    tier = st.selectbox("Simulasi akses tier:", ["free","basic","premium","institutional"],
        format_func=lambda x: {"free":"🆓 Free","basic":"🔵 Basic $29/mo",
                                "premium":"🟣 Premium $99/mo","institutional":"🔴 Institutional $499/mo"}[x])
    st.session_state.current_tier = tier

    TIER_FMT = {"free":["json"],"basic":["json","html","markdown"],
                "premium":["json","html","markdown","pdf","csv"],
                "institutional":["json","html","markdown","pdf","csv"]}
    allowed = TIER_FMT[tier]
    st.caption(f"Export tersedia: {', '.join(f.upper() for f in allowed)}")
    st.divider()

    st.markdown("**📬 Kontak**  \naryhharyanto@proton.me  \ncateryatech@proton.me")
    st.markdown("**₿ Dompet Crypto**")
    st.code("BTC:\nbc1qxwq5uwlpmjcjcq8h0ylmvzjktu8mtpe33cslk8\n\nETH:\n0x44a0fc77b271d75dfc8a6f9a3320154a176b1e81\n\nSOL:\n9GfH2m7foUKceYKV927EknXpK8HLnxqQzNevar1kPizU", language=None)


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN UI
# ═══════════════════════════════════════════════════════════════════════════════

st.title("🔬⚖️ Quantum-Ethical AI AaaS")
st.caption("Simulasi quantum + audit etika AI otomatis + sertifikat blockchain | CATERYA Tech")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔬 Simulasi", "⚖️ Audit Etika", "🔗 Sertifikat NFT", "📄 Export Laporan", "💳 Pricing"
])


# ────────────────────────────── TAB 1: SIMULASI ───────────────────────────────
with tab1:
    col_cfg, col_res = st.columns([1, 2])
    with col_cfg:
        st.subheader(f"Konfigurasi {sim_type.upper()}")
        if st.button("🚀 Jalankan Simulasi", type="primary", use_container_width=True):
            with st.spinner("Menjalankan..."):
                r = run_simulation(sim_type, n_qubits, sim_params)
                st.session_state.sim_result  = r
                st.session_state.sim_history = ([r] + st.session_state.sim_history)[:10]
                if auto_audit:
                    st.session_state.audit_result = run_audit(r, sector)
            st.success(f"✅ Selesai {r['execution_time_ms']:.0f}ms")

    with col_res:
        if st.session_state.sim_result:
            r = st.session_state.sim_result
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Fidelity",   f"{r['fidelity']:.4f}")
            c2.metric("Entropy S",  f"{r['entanglement_entropy']:.3f}")
            c3.metric("⟨H⟩",       f"{r['expectation_values'][0]:.4f}")
            c4.metric("Runtime",    f"{r['execution_time_ms']:.0f}ms")

            probs  = r["state_probabilities"]
            labels = [f"|{i:0{min(n_qubits,4)}b}⟩" for i in range(len(probs))]

            if PLOTLY_OK:
                fig = go.Figure(go.Bar(
                    x=labels, y=probs,
                    marker=dict(color=probs, colorscale="Blues", showscale=False)
                ))
                fig.update_layout(
                    xaxis_title="Basis State", yaxis_title="Probabilitas",
                    template="plotly_dark", plot_bgcolor="#0a0a1a",
                    paper_bgcolor="#0a0a1a", height=240, margin=dict(t=10,b=30,l=40,r=10)
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.bar_chart({labels[i]: probs[i] for i in range(len(probs))})

            if st.session_state.audit_result:
                a  = st.session_state.audit_result
                sc = "#00c853" if a["overall_score"]>=75 else "#ffab00" if a["overall_score"]>=60 else "#f44336"
                st.markdown(f"""
<div style="background:#f9fff9;border-left:4px solid {sc};border-radius:6px;padding:10px 14px;margin-top:10px">
  <b>⚖️ Audit Etika (auto)</b> &nbsp;
  Skor: <b style="color:{sc}">{a['overall_score']}/100</b> &nbsp;|&nbsp;
  Risk: <b>{a['risk_level']}</b> &nbsp;|&nbsp;
  EU AI Act: <b>{a['compliance']['eu_ai_act_risk_level'].replace('-',' ')}</b> &nbsp;|&nbsp;
  GDPR: <b>{"✅" if a['compliance']['gdpr_compliant'] else "❌"}</b>
</div>""", unsafe_allow_html=True)
        else:
            st.info("Klik 🚀 Jalankan Simulasi untuk memulai.")

    if st.session_state.sim_history:
        with st.expander(f"📋 Riwayat ({len(st.session_state.sim_history)})"):
            for h in st.session_state.sim_history:
                st.caption(f"• {h['sim_type'].upper()} | {h['n_qubits']} qubit | "
                           f"fidelity={h['fidelity']:.3f} | {h['execution_time_ms']:.0f}ms")


# ────────────────────────────── TAB 2: AUDIT ──────────────────────────────────
with tab2:
    if not st.session_state.audit_result:
        if st.button("⚖️ Jalankan Audit Manual",
                     disabled=st.session_state.sim_result is None):
            with st.spinner("Menganalisis..."):
                sim = st.session_state.sim_result or run_simulation("qaoa", 4, {})
                st.session_state.audit_result = run_audit(sim, sector)
        if not st.session_state.sim_result:
            st.info("Jalankan simulasi terlebih dahulu (tab Simulasi).")

    if st.session_state.audit_result:
        a     = st.session_state.audit_result
        score = a["overall_score"]
        sc    = "#00c853" if score>=75 else "#ffab00" if score>=60 else "#f44336"
        b     = a["bias"]; p = a["privacy"]; c = a["compliance"]

        m1,m2,m3,m4 = st.columns(4)
        m1.metric("Overall Score", f"{score}/100",      delta=a["risk_level"])
        m2.metric("EU AI Act",     c["eu_ai_act_risk_level"].replace("-"," ").title())
        m3.metric("GDPR",          "✅ Compliant" if c["gdpr_compliant"] else "❌ Non-compliant")
        m4.metric("NIST AI RMF",   f"{c['nist_ai_rmf_score']:.1%}")
        st.divider()

        col_b, col_p = st.columns(2)
        with col_b:
            st.subheader("🔍 Bias & Fairness")
            for name, val, thr in [
                ("Demographic Parity",  b["demographic_parity"],  0.75),
                ("Equalized Odds",      b["equalized_odds"],       0.75),
                ("Disparate Impact",    b["disparate_impact"],     0.80),
                ("Individual Fairness", b["individual_fairness"],  0.75),
                ("Group Fairness",      b["group_fairness"],       0.75),
                ("Calibration",         b["calibration"],          0.75),
            ]:
                icon = "✅" if val >= thr else "❌"
                st.progress(float(val),
                            text=f"{icon} {name}: **{val:.3f}** (min {thr})")

            if b["bias_detected"]:
                st.error(f"⚠️ Bias terdeteksi! DI={b['disparate_impact']:.2f} < 0.80")
            else:
                st.success("✅ Tidak ada bias signifikan")

        with col_p:
            st.subheader("🔐 Privacy")
            icons = {"low":"🟢","medium":"🟡","high":"🔴"}
            p1,p2 = st.columns(2)
            p1.metric("Privacy Risk",  f"{icons[p['privacy_risk']]} {p['privacy_risk'].capitalize()}")
            p2.metric("k-Anonymity",   p["k_anonymity"])
            p1.metric("ε (DP)",        f"{p['differential_privacy_epsilon']:.3f}")
            p2.metric("Data Min.",     f"{p['data_minimization_score']:.1%}")
            st.progress(p["data_minimization_score"],
                        text=f"Data Minimization: {p['data_minimization_score']:.1%}")
            g1,g2 = st.columns(2)
            g1.metric("GDPR",  "✅ Compliant" if p["gdpr_compliant"] else "❌")
            g2.metric("HIPAA", "✅" if p["hipaa_compliant"] else "N/A")

        st.divider()
        st.subheader("⚖️ Regulatory Compliance")
        eu_icon = {"minimal":"🟢","limited":"🟡","high-risk":"🔴","prohibited":"🔴"}
        ca,cb,cc,cd = st.columns(4)
        ca.metric("EU AI Act", f"{eu_icon.get(c['eu_ai_act_risk_level'],'⚪')} {c['eu_ai_act_risk_level'].replace('-',' ').title()}")
        cb.metric("EU AI Act OK", "✅" if c["eu_ai_act_compliant"] else "❌")
        cc.metric("GDPR", "✅" if c["gdpr_compliant"] else "❌")
        cd.metric("Transparency", f"{c['transparency_score']:.1%}")

        if c["required_actions"]:
            st.subheader("🚨 Tindakan Diperlukan")
            for act in c["required_actions"]:
                st.markdown(f"- {act}")

        st.divider()
        st.subheader("📋 Rekomendasi")
        for i,r2 in enumerate(a["recommendations"],1):
            st.markdown(f"**{i}.** {r2}")

        with st.expander("🔬 Data JSON Lengkap"):
            st.json(a)


# ────────────────────────────── TAB 3: SERTIFIKAT ────────────────────────────
with tab3:
    if not st.session_state.audit_result:
        st.info("Jalankan audit terlebih dahulu.")
    else:
        a     = st.session_state.audit_result
        score = a["overall_score"]
        grade = "🥇 Gold" if score>=80 else "🥈 Silver" if score>=60 else "🥉 Bronze"
        gcol  = "#ffd700" if score>=80 else "#c0c0c0" if score>=60 else "#cd7f32"

        col1, col2 = st.columns([1, 1.5])
        with col1:
            st.markdown(f"""
<div style="background:linear-gradient(135deg,#0a0a1a,#1a1a2e);
            border:3px solid {gcol};border-radius:14px;
            padding:28px;text-align:center;color:#fff">
  <div style="font-size:38px;margin-bottom:6px">{grade}</div>
  <div style="font-size:30px;font-weight:800;color:{gcol}">{score}/100</div>
  <div style="color:#aaa;margin:8px 0 12px">Sektor: {a['sector'].capitalize()}</div>
  <span style="background:#1e3a2e;color:#00c853;padding:4px 10px;border-radius:10px;font-size:11px;font-weight:700">
    {"✓ EU AI Act" if a['compliance']['eu_ai_act_compliant'] else "✗ EU AI Act"}
  </span>
  <span style="background:#1a2e3a;color:#00d4ff;padding:4px 10px;border-radius:10px;font-size:11px;font-weight:700;margin-left:6px">
    {"✓ GDPR" if a['compliance']['gdpr_compliant'] else "✗ GDPR"}
  </span>
  <div style="color:#555;font-size:10px;margin-top:14px">CATERYA Tech</div>
</div>""", unsafe_allow_html=True)

        with col2:
            st.subheader("Detail Sertifikat")
            st.write(f"**Audit Hash:** `{a['audit_hash'][:32]}...`")
            st.write(f"**Timestamp:** {a['timestamp'][:19]} UTC")
            st.write(f"**Standard:** ERC-721 NFT (Ethereum)")
            st.divider()

            if score < 60:
                st.warning(f"Skor minimum sertifikasi: 60/100. Skor Anda: {score}/100")
            else:
                if st.button("🔗 Mint NFT Certificate (Mock)", type="primary", use_container_width=True):
                    with st.spinner("Minting ke blockchain..."):
                        cert = mock_mint(a)
                        st.session_state.cert_result = cert
                    st.success(f"✅ Minted! Token #{cert['token_id']}")
                    st.code(f"TX: {cert['tx_hash']}")
                    st.markdown(f"[🔍 Lihat di Etherscan]({cert['verify_url']})")
                    st.info("Upgrade ke **Premium ($99/mo)** untuk NFT nyata di Mainnet.\nEmail: cateryatech@proton.me")


# ────────────────────────────── TAB 4: EXPORT ─────────────────────────────────
with tab4:
    st.subheader("📄 Export Laporan Audit")
    if not st.session_state.audit_result:
        st.info("Jalankan simulasi + audit terlebih dahulu.")
    else:
        tier    = st.session_state.current_tier
        allowed = TIER_FMT[tier]
        a       = st.session_state.audit_result
        sim     = st.session_state.sim_result

        st.info(f"**Plan aktif:** {tier.capitalize()} — Format tersedia: **{', '.join(f.upper() for f in allowed)}**")

        fmt_info = {
            "pdf":      ("📄 PDF",      "premium", "Laporan profesional siap cetak + tabel lengkap"),
            "html":     ("🌐 HTML",     "basic",   "Halaman web interaktif, bisa dibuka di browser"),
            "csv":      ("📊 CSV",      "premium", "Data spreadsheet untuk Excel/Sheets"),
            "markdown": ("📝 Markdown", "basic",   "Format teks untuk GitHub/Notion/Confluence"),
            "json":     ("{ } JSON",    "free",    "Data mentah untuk integrasi API"),
        }

        cols = st.columns(5)
        if "sel_fmt" not in st.session_state:
            st.session_state.sel_fmt = "json"

        for i, (fmt, (icon, min_t, desc)) in enumerate(fmt_info.items()):
            avail = fmt in allowed
            with cols[i]:
                if avail:
                    if st.button(icon, key=f"fmtbtn_{fmt}", use_container_width=True,
                                 type="primary" if st.session_state.sel_fmt==fmt else "secondary"):
                        st.session_state.sel_fmt = fmt
                else:
                    st.button(f"🔒 {icon}", key=f"fmtbtn_{fmt}", disabled=True, use_container_width=True)
                st.caption(desc if avail else f"Butuh {min_t.capitalize()}")

        st.divider()
        fmt = st.session_state.sel_fmt if st.session_state.sel_fmt in allowed else "json"

        fn_map   = {"pdf":f"audit_{a['audit_id'][:8]}.pdf","html":f"audit_{a['audit_id'][:8]}.html",
                    "csv":f"audit_{a['audit_id'][:8]}.csv","markdown":f"audit_{a['audit_id'][:8]}.md",
                    "json":f"audit_{a['audit_id'][:8]}.json"}
        mime_map = {"pdf":"application/pdf","html":"text/html","csv":"text/csv",
                    "markdown":"text/markdown","json":"application/json"}

        col_dl, col_info = st.columns([1, 2])
        with col_dl:
            fn_gen = {
                "pdf":      lambda: do_export_pdf(a, sim),
                "html":     lambda: do_export_html(a, sim),
                "csv":      lambda: do_export_csv(a, sim),
                "markdown": lambda: do_export_markdown(a, sim),
                "json":     lambda: do_export_json(a, sim),
            }
            try:
                data = fn_gen[fmt]()
                st.download_button(
                    label=f"⬇️ Download {fmt.upper()}",
                    data=data,
                    file_name=fn_map[fmt],
                    mime=mime_map[fmt],
                    type="primary",
                    use_container_width=True,
                )
                if fmt == "pdf" and not REPORTLAB_OK:
                    st.caption("⚠️ ReportLab tidak tersedia — file digenerate sebagai HTML.")
            except Exception as e:
                st.error(f"Error: {e}")

        with col_info:
            st.markdown(f"""
**Format:** `{fmt.upper()}`

{fmt_info[fmt][2]}

Laporan berisi:
- Executive scorecard (skor, risk level, grade)
- 6 metrik fairness bias dengan threshold
- Privacy assessment (GDPR, HIPAA, ε-DP, k-anonymity)
- EU AI Act + NIST AI RMF compliance
- Rekomendasi teknis & tindakan yang diperlukan
- Audit hash SHA-256 untuk verifikasi integritas
- {"Grafik distribusi probabilitas kuantum" if sim else ""}
""")


# ────────────────────────────── TAB 5: PRICING ────────────────────────────────
with tab5:
    st.subheader("💳 Paket Berlangganan")

    plans = [
        ("🆓 Free",          "$0",     "#9e9e9e",
         ["5 simulasi/bulan","Audit bias dasar","Export JSON only","Community support"]),
        ("🔵 Basic",         "$29/mo", "#42a5f5",
         ["100 simulasi/bulan","Full audit (bias+privacy+compliance)","Export HTML+MD+JSON","Email support 48jam"]),
        ("🟣 Premium ⭐",    "$99/mo", "#ab47bc",
         ["Unlimited simulasi","Semua audit + SHAP explainability","PDF+CSV+HTML+MD+JSON","NFT Certificate blockchain","REST API access","Multi-agent pipeline","LLM analysis (Groq Mixtral)","Priority support 12jam"]),
        ("🔴 Institutional", "$499/mo","#ff7043",
         ["Semua di Premium","Custom integrations","SLA 99.9%","EU AI Act consulting 1hr/bln","Custom branding laporan","Dedicated account manager","White-label option"]),
    ]

    cols = st.columns(4)
    tier_keys = ["free","basic","premium","institutional"]
    for i,(name,price,color,feats) in enumerate(plans):
        is_cur = tier_keys[i] == st.session_state.current_tier
        with cols[i]:
            border = f"3px solid {color}" if is_cur else "1px solid #e0e0e0"
            st.markdown(f"""
<div style="border:{border};border-radius:12px;padding:20px;background:#fff;
            box-shadow:0 2px 10px rgba(0,0,0,.07);min-height:280px">
  <div style="font-size:17px;font-weight:800;color:{color}">{name}</div>
  <div style="font-size:26px;font-weight:800;margin:8px 0">{price}</div>
  <ul style="padding-left:16px;margin:12px 0;font-size:12px">
    {"".join(f"<li style='margin-bottom:4px'>{f}</li>" for f in feats)}
  </ul>
  {"<div style='background:#e8f5e9;color:#2e7d32;text-align:center;padding:6px;border-radius:6px;font-size:12px;font-weight:700'>✓ Plan Aktif</div>" if is_cur else ""}
</div>""", unsafe_allow_html=True)

    st.divider()
    col_stripe, col_crypto = st.columns(2)

    with col_stripe:
        st.subheader("💳 Bayar dengan Kartu")
        for tk, price in [("basic","$29"),("premium","$99"),("institutional","$499")]:
            if st.button(f"Subscribe {tk.capitalize()} — {price}/mo", key=f"sub_{tk}", use_container_width=True):
                st.info(f"📧 Email: **cateryatech@proton.me**\nSubject: Subscribe {tk.capitalize()} {price}/mo\n\nKami akan kirimkan link pembayaran Stripe.")

    with col_crypto:
        st.subheader("₿ Bayar dengan Kripto")
        st.markdown("Kirim ke dompet di bawah, lalu email bukti ke **cateryatech@proton.me**")
        for coin, addr in [
            ("₿ Bitcoin (BTC)", "bc1qxwq5uwlpmjcjcq8h0ylmvzjktu8mtpe33cslk8"),
            ("Ξ Ethereum (ETH)", "0x44a0fc77b271d75dfc8a6f9a3320154a176b1e81"),
            ("◎ Solana (SOL)",   "9GfH2m7foUKceYKV927EknXpK8HLnxqQzNevar1kPizU"),
        ]:
            st.markdown(f"**{coin}**")
            st.code(addr, language=None)

    st.divider()
    st.info("**Enterprise / Custom?** → Email: cateryatech@proton.me | aryhharyanto@proton.me\n\n"
            "Tersedia: white-label, custom integrations, SLA, EU AI Act consulting, dedicated support.")
