"""
Report Export Service
Converts audit reports to: PDF, HTML, JSON, CSV, Markdown
Tier gating: Free=JSON only, Basic=+HTML, Premium/Institutional=+PDF+CSV+MD
"""

import io
import json
import csv
import hashlib
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# ─── PDF via ReportLab ────────────────────────────────────────────────────────
try:
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.units import cm, mm
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, PageBreak, KeepTogether
    )
    from reportlab.graphics.shapes import Drawing, Rect, String
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    logger.warning("ReportLab not installed — PDF export disabled. Run: pip install reportlab")


# ─── Color palette ────────────────────────────────────────────────────────────
BRAND_BLUE   = colors.HexColor("#00d4ff")
BRAND_DARK   = colors.HexColor("#0a0a1a")
BRAND_NAVY   = colors.HexColor("#1a1a2e")
SUCCESS      = colors.HexColor("#00c853")
WARNING      = colors.HexColor("#ffab00")
DANGER       = colors.HexColor("#f44336")
LIGHT_GRAY   = colors.HexColor("#f5f5f5")
MID_GRAY     = colors.HexColor("#9e9e9e")
TEXT_COLOR   = colors.HexColor("#212121")


def _risk_color(risk: str) -> colors.HexColor:
    return {
        "MINIMAL": SUCCESS, "LOW": SUCCESS,
        "MEDIUM": WARNING, "HIGH": DANGER, "CRITICAL": DANGER
    }.get(risk, MID_GRAY)


def _score_color(score: float) -> colors.HexColor:
    if score >= 75: return SUCCESS
    if score >= 60: return WARNING
    return DANGER


def _bool_str(v: bool) -> str:
    return "✓  Compliant" if v else "✗  Non-compliant"


# ─── PDF Export ───────────────────────────────────────────────────────────────

def export_pdf(audit: Dict[str, Any], sim: Optional[Dict] = None,
               cert: Optional[Dict] = None, branding: Optional[Dict] = None) -> bytes:
    """
    Generate a professional PDF audit report.
    Returns raw bytes ready to stream or save.
    """
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError("ReportLab not installed. Run: pip install reportlab")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title=f"Ethical AI Audit Report — {audit.get('audit_id','')[:12].upper()}",
        author="CATERYA Tech — Quantum-Ethical AI AaaS",
        subject=f"Sector: {audit.get('sector','').capitalize()}"
    )

    styles = getSampleStyleSheet()
    brand_name = branding.get("name", "CATERYA Tech") if branding else "CATERYA Tech"

    # Custom styles
    h1 = ParagraphStyle("H1", parent=styles["Heading1"],
                         textColor=BRAND_DARK, fontSize=22, spaceAfter=6,
                         fontName="Helvetica-Bold")
    h2 = ParagraphStyle("H2", parent=styles["Heading2"],
                         textColor=BRAND_NAVY, fontSize=14, spaceBefore=14, spaceAfter=4,
                         fontName="Helvetica-Bold")
    h3 = ParagraphStyle("H3", parent=styles["Heading3"],
                         textColor=TEXT_COLOR, fontSize=11, spaceBefore=8, spaceAfter=2,
                         fontName="Helvetica-Bold")
    body = ParagraphStyle("Body", parent=styles["Normal"],
                          fontSize=9.5, leading=14, textColor=TEXT_COLOR)
    small = ParagraphStyle("Small", parent=styles["Normal"],
                            fontSize=8, textColor=MID_GRAY)
    caption = ParagraphStyle("Caption", parent=styles["Normal"],
                              fontSize=8.5, textColor=MID_GRAY, alignment=TA_CENTER)

    story = []

    # ── Cover header ──────────────────────────────────────────────────────────
    header_data = [[
        Paragraph(f"<font color='#00d4ff'><b>QUANTUM-ETHICAL AI AaaS</b></font>", h1),
        Paragraph(f"<font color='#9e9e9e'>{brand_name}</font>", body),
    ]]
    header_tbl = Table(header_data, colWidths=["70%", "30%"])
    header_tbl.setStyle(TableStyle([
        ("VALIGN",    (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",     (1, 0), (1, 0),   "RIGHT"),
        ("LINEBELOW", (0, 0), (-1, 0),  1, BRAND_BLUE),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
    ]))
    story.append(header_tbl)
    story.append(Spacer(1, 0.5*cm))

    # ── Title block ───────────────────────────────────────────────────────────
    audit_id = audit.get("audit_id", "N/A")
    sector   = audit.get("sector", "general").capitalize()
    ts       = audit.get("timestamp", datetime.utcnow().isoformat())[:19].replace("T", " ")
    score    = audit.get("overall_score", 0)
    risk     = audit.get("risk_level", "UNKNOWN")

    title_data = [[
        Paragraph(f"<b>Ethical AI Audit Report</b>", ParagraphStyle("T",
            parent=h1, fontSize=18, textColor=BRAND_NAVY)),
        ""
    ], [
        Paragraph(f"Audit ID: <b>{audit_id[:16].upper()}</b>", body),
        Paragraph(f"Date: <b>{ts} UTC</b>", ParagraphStyle("R", parent=body, alignment=TA_RIGHT)),
    ], [
        Paragraph(f"Sector: <b>{sector}</b>", body),
        Paragraph(f"Generated by Quantum-Ethical AI AaaS", small),
    ]]
    title_tbl = Table(title_data, colWidths=["55%", "45%"])
    title_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT_GRAY),
        ("SPAN",       (0, 0), (-1, 0)),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",      (1, 1), (1, -1),  "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("GRID",       (0, 0), (-1, -1), 0.25, colors.HexColor("#e0e0e0")),
    ]))
    story.append(title_tbl)
    story.append(Spacer(1, 0.7*cm))

    # ── Executive scorecard ───────────────────────────────────────────────────
    story.append(Paragraph("Executive Scorecard", h2))

    sc = _score_color(score)
    rc = _risk_color(risk)
    bias      = audit.get("bias", {})
    privacy   = audit.get("privacy", {})
    compliance = audit.get("compliance", {})

    scorecard_data = [
        ["Metric", "Value", "Status"],
        ["Overall Ethics Score",  f"{score}/100",
            "PASS" if score >= 60 else "FAIL"],
        ["Risk Level",            risk,
            "Acceptable" if risk in ("MINIMAL","LOW") else "Review Required"],
        ["EU AI Act Classification", compliance.get("eu_ai_act_risk_level","N/A").replace("-"," ").title(),
            "Compliant" if compliance.get("eu_ai_act_compliant") else "Action Required"],
        ["GDPR Compliance",       _bool_str(compliance.get("gdpr_compliant", False)), ""],
        ["HIPAA Compliance",      _bool_str(privacy.get("hipaa_compliant", False)), ""],
        ["Bias Detected",         "Yes — remediation needed" if bias.get("bias_detected") else "No significant bias", ""],
        ["NIST AI RMF Score",     f"{compliance.get('nist_ai_rmf_score', 0):.2%}", ""],
    ]

    col_w = [5.5*cm, 5.5*cm, 5.5*cm]
    sc_tbl = Table(scorecard_data, colWidths=col_w)
    sc_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),   BRAND_NAVY),
        ("TEXTCOLOR",     (0, 0), (-1, 0),   colors.white),
        ("FONTNAME",      (0, 0), (-1, 0),   "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1),  9),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1),  [colors.white, LIGHT_GRAY]),
        ("GRID",          (0, 0), (-1, -1),  0.25, colors.HexColor("#e0e0e0")),
        ("TOPPADDING",    (0, 0), (-1, -1),  5),
        ("BOTTOMPADDING", (0, 0), (-1, -1),  5),
        ("LEFTPADDING",   (0, 0), (-1, -1),  8),
        # Color the score cell
        ("BACKGROUND",    (1, 1), (1, 1),    sc),
        ("TEXTCOLOR",     (1, 1), (1, 1),    colors.white),
        ("FONTNAME",      (1, 1), (1, 1),    "Helvetica-Bold"),
        ("FONTSIZE",      (1, 1), (1, 1),    11),
        # Color risk cell
        ("BACKGROUND",    (1, 2), (1, 2),    rc),
        ("TEXTCOLOR",     (1, 2), (1, 2),    colors.white),
        ("FONTNAME",      (1, 2), (1, 2),    "Helvetica-Bold"),
    ]))
    story.append(sc_tbl)
    story.append(Spacer(1, 0.6*cm))

    # ── Simulation summary (if present) ──────────────────────────────────────
    if sim:
        story.append(Paragraph("Quantum Simulation Summary", h2))
        sim_data = [
            ["Parameter", "Value"],
            ["Simulation Type",      sim.get("sim_type","N/A").upper()],
            ["Number of Qubits",     str(sim.get("n_qubits","N/A"))],
            ["Circuit Fidelity",     f"{sim.get('fidelity',0):.4f}"],
            ["Entanglement Entropy", f"{sim.get('entanglement_entropy',0):.4f}"],
            ["Expectation Value ⟨H⟩", f"{sim.get('expectation_values',[0])[0]:.4f}"],
            ["Execution Time",       f"{sim.get('execution_time_ms',0):.1f} ms"],
        ]
        sim_tbl = Table(sim_data, colWidths=[8*cm, 8.5*cm])
        sim_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0),   BRAND_BLUE),
            ("TEXTCOLOR",     (0, 0), (-1, 0),   BRAND_DARK),
            ("FONTNAME",      (0, 0), (-1, 0),   "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1),  9),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1),  [colors.white, LIGHT_GRAY]),
            ("GRID",          (0, 0), (-1, -1),  0.25, colors.HexColor("#e0e0e0")),
            ("TOPPADDING",    (0, 0), (-1, -1),  5),
            ("BOTTOMPADDING", (0, 0), (-1, -1),  5),
            ("LEFTPADDING",   (0, 0), (-1, -1),  8),
        ]))
        story.append(sim_tbl)
        story.append(Spacer(1, 0.6*cm))

    # ── Bias Analysis ─────────────────────────────────────────────────────────
    story.append(Paragraph("Bias & Fairness Analysis", h2))

    bias_rows = [
        ["Fairness Metric", "Score", "Threshold", "Pass/Fail"],
        ["Demographic Parity",   f"{bias.get('demographic_parity',0):.3f}", "≥ 0.75",
            "PASS" if bias.get('demographic_parity',0) >= 0.75 else "FAIL"],
        ["Equalized Odds",       f"{bias.get('equalized_odds',0):.3f}",    "≥ 0.75",
            "PASS" if bias.get('equalized_odds',0) >= 0.75 else "FAIL"],
        ["Disparate Impact",     f"{bias.get('disparate_impact',0):.3f}",  "≥ 0.80 (4/5 rule)",
            "PASS" if bias.get('disparate_impact',0) >= 0.80 else "FAIL"],
        ["Individual Fairness",  f"{bias.get('individual_fairness',0):.3f}", "≥ 0.75",
            "PASS" if bias.get('individual_fairness',0) >= 0.75 else "FAIL"],
        ["Group Fairness",       f"{bias.get('group_fairness',0):.3f}",    "≥ 0.75",
            "PASS" if bias.get('group_fairness',0) >= 0.75 else "FAIL"],
        ["Calibration",          f"{bias.get('calibration',0):.3f}",       "≥ 0.75",
            "PASS" if bias.get('calibration',0) >= 0.75 else "FAIL"],
    ]
    b_tbl = Table(bias_rows, colWidths=[5.5*cm, 3*cm, 5*cm, 3*cm])
    b_style = [
        ("BACKGROUND",    (0, 0), (-1, 0), BRAND_NAVY),
        ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
        ("GRID",          (0, 0), (-1, -1), 0.25, colors.HexColor("#e0e0e0")),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("ALIGN",         (1, 0), (3, -1), "CENTER"),
    ]
    for i, row in enumerate(bias_rows[1:], 1):
        col = SUCCESS if row[3] == "PASS" else DANGER
        b_style.append(("TEXTCOLOR", (3, i), (3, i), col))
        b_style.append(("FONTNAME",  (3, i), (3, i), "Helvetica-Bold"))
    b_tbl.setStyle(TableStyle(b_style))
    story.append(b_tbl)

    if bias.get("bias_detected"):
        affected = ", ".join(bias.get("affected_groups", [])) or "unspecified"
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(
            f"⚠  <b>Bias alert:</b> Disparate impact below 80% threshold. "
            f"Affected groups: {affected}. Immediate remediation recommended.",
            ParagraphStyle("warn", parent=body, textColor=DANGER, backColor=colors.HexColor("#fff3e0"),
                           borderPad=4, leftIndent=6)
        ))
    story.append(Spacer(1, 0.6*cm))

    # ── Privacy Section ───────────────────────────────────────────────────────
    story.append(Paragraph("Privacy Assessment", h2))
    p_rows = [
        ["Privacy Metric", "Value", "Notes"],
        ["k-Anonymity",              str(privacy.get("k_anonymity","N/A")), "Minimum group size"],
        ["l-Diversity",              f"{privacy.get('l_diversity',0):.2f}",  "Sensitive attribute diversity"],
        ["Differential Privacy (ε)", f"{privacy.get('differential_privacy_epsilon',0):.3f}",
            "Lower = stronger privacy (target < 0.5)"],
        ["Data Minimization Score",  f"{privacy.get('data_minimization_score',0):.2%}", ""],
        ["Privacy Risk Level",       privacy.get("privacy_risk","N/A").capitalize(), ""],
        ["GDPR Compliant",           _bool_str(privacy.get("gdpr_compliant", False)), "Art. 25 Privacy by Design"],
        ["HIPAA Compliant",          _bool_str(privacy.get("hipaa_compliant", False)), "Healthcare data only"],
    ]
    p_tbl = Table(p_rows, colWidths=[5*cm, 3.5*cm, 8*cm])
    p_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), BRAND_NAVY),
        ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
        ("GRID",          (0, 0), (-1, -1), 0.25, colors.HexColor("#e0e0e0")),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
    ]))
    story.append(p_tbl)
    story.append(Spacer(1, 0.6*cm))

    # ── Compliance ────────────────────────────────────────────────────────────
    story.append(Paragraph("Regulatory Compliance", h2))
    c_rows = [
        ["Framework", "Status", "Score / Detail"],
        ["EU AI Act",      compliance.get("eu_ai_act_risk_level","N/A").replace("-"," ").title(),
            "Compliant" if compliance.get("eu_ai_act_compliant") else "Action Required"],
        ["GDPR",           "Compliant" if compliance.get("gdpr_compliant") else "Non-compliant",
            "Art. 5 & 25"],
        ["NIST AI RMF",    f"{compliance.get('nist_ai_rmf_score',0):.2%}",
            "Target ≥ 80%"],
        ["Transparency",   f"{compliance.get('transparency_score',0):.2%}",
            "Explainability score"],
        ["Accountability", f"{compliance.get('accountability_score',0):.2%}",
            "Human oversight in place"],
    ]
    c_tbl = Table(c_rows, colWidths=[5*cm, 4.5*cm, 7*cm])
    c_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), BRAND_NAVY),
        ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
        ("GRID",          (0, 0), (-1, -1), 0.25, colors.HexColor("#e0e0e0")),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
    ]))
    story.append(c_tbl)

    required = compliance.get("required_actions", [])
    if required:
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph("<b>Required Actions:</b>", h3))
        for action in required:
            story.append(Paragraph(f"• {action}", body))
    story.append(Spacer(1, 0.6*cm))

    # ── Recommendations ───────────────────────────────────────────────────────
    story.append(Paragraph("Recommendations", h2))
    recs = audit.get("recommendations", [])
    for i, rec in enumerate(recs, 1):
        story.append(Paragraph(f"{i}.  {rec}", body))
        story.append(Spacer(1, 0.15*cm))
    story.append(Spacer(1, 0.6*cm))

    # ── Certificate section ───────────────────────────────────────────────────
    if cert:
        story.append(PageBreak())
        story.append(Paragraph("Blockchain Certificate", h2))
        cert_data = [
            ["Field", "Value"],
            ["Certificate Status",  "Minted" if cert.get("success") else "Not Minted"],
            ["Token ID",            str(cert.get("token_id","N/A"))],
            ["Transaction Hash",    cert.get("tx_hash","N/A")[:30]+"..."],
            ["Network",             cert.get("network","N/A")],
            ["Metadata URI",        cert.get("metadata_uri","N/A")[:40]+"..."],
        ]
        ct_tbl = Table(cert_data, colWidths=[5*cm, 11.5*cm])
        ct_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), BRAND_NAVY),
            ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
            ("GRID",          (0, 0), (-1, -1), 0.25, colors.HexColor("#e0e0e0")),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ]))
        story.append(ct_tbl)
        story.append(Spacer(1, 0.4*cm))

    # ── Audit integrity footer ────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", color=BRAND_BLUE, thickness=1))
    story.append(Spacer(1, 0.2*cm))
    audit_hash = audit.get("audit_hash","N/A")
    story.append(Paragraph(
        f"<b>Audit Integrity Hash (SHA-256):</b> {audit_hash}",
        ParagraphStyle("hash", parent=small, fontName="Courier", fontSize=7.5)
    ))
    story.append(Paragraph(
        f"This report was generated by Quantum-Ethical AI AaaS by CATERYA Tech on {ts} UTC. "
        f"Contact: cateryatech@proton.me | aryhharyanto@proton.me",
        caption
    ))

    doc.build(story)
    return buf.getvalue()


# ─── HTML Export ──────────────────────────────────────────────────────────────

def export_html(audit: Dict[str, Any], sim: Optional[Dict] = None,
                cert: Optional[Dict] = None) -> str:
    """Generate a standalone, self-contained HTML report."""

    score   = audit.get("overall_score", 0)
    risk    = audit.get("risk_level", "UNKNOWN")
    sector  = audit.get("sector", "general").capitalize()
    bias    = audit.get("bias", {})
    privacy = audit.get("privacy", {})
    comp    = audit.get("compliance", {})
    recs    = audit.get("recommendations", [])
    ts      = audit.get("timestamp", datetime.utcnow().isoformat())[:19].replace("T", " ")
    aid     = audit.get("audit_id", "N/A")

    score_color = "#00c853" if score >= 75 else "#ffab00" if score >= 60 else "#f44336"
    risk_color  = score_color

    def row(label, val, extra=""):
        return f"<tr><td>{label}</td><td><b>{val}</b></td><td>{extra}</td></tr>"

    def bool_badge(v):
        c = "#00c853" if v else "#f44336"
        t = "✓ Compliant" if v else "✗ Non-compliant"
        return f"<span style='color:{c};font-weight:700'>{t}</span>"

    recs_html = "".join(f"<li>{r}</li>" for r in recs)

    sim_section = ""
    if sim:
        sim_section = f"""
        <section>
          <h2>⚛️ Quantum Simulation</h2>
          <table>
            <tr><th>Parameter</th><th>Value</th></tr>
            {row("Type", sim.get("sim_type","N/A").upper())}
            {row("Qubits", sim.get("n_qubits","N/A"))}
            {row("Fidelity", f"{sim.get('fidelity',0):.4f}")}
            {row("Entanglement Entropy", f"{sim.get('entanglement_entropy',0):.4f}")}
            {row("Execution Time", f"{sim.get('execution_time_ms',0):.1f} ms")}
          </table>
        </section>"""

    cert_section = ""
    if cert:
        cert_section = f"""
        <section>
          <h2>🔗 Blockchain Certificate</h2>
          <table>
            <tr><th>Field</th><th>Value</th></tr>
            {row("Status", "Minted ✓" if cert.get("success") else "Not minted")}
            {row("Token ID", cert.get("token_id","N/A"))}
            {row("TX Hash", cert.get("tx_hash","N/A"))}
            {row("Network", cert.get("network","N/A"))}
          </table>
        </section>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Ethical AI Audit — {aid[:12].upper()}</title>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{font-family:'Segoe UI',Arial,sans-serif;background:#f5f7fa;color:#212121;font-size:14px}}
    .container{{max-width:960px;margin:0 auto;padding:24px}}
    header{{background:linear-gradient(135deg,#0a0a1a,#1a1a2e);color:#fff;padding:28px 32px;border-radius:10px;margin-bottom:24px}}
    header h1{{color:#00d4ff;font-size:24px;margin-bottom:4px}}
    header p{{color:#aaa;font-size:13px}}
    .badge{{display:inline-block;padding:4px 12px;border-radius:20px;font-weight:700;font-size:13px;color:#fff}}
    .score-badge{{background:{score_color};font-size:26px;padding:8px 20px;border-radius:8px}}
    .risk-badge{{background:{risk_color};}}
    .cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px;margin:20px 0}}
    .card{{background:#fff;border-radius:8px;padding:16px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.08)}}
    .card .val{{font-size:22px;font-weight:700;margin:6px 0}}
    .card .label{{font-size:11px;color:#888;text-transform:uppercase;letter-spacing:.5px}}
    section{{background:#fff;border-radius:8px;padding:20px 24px;margin-bottom:20px;box-shadow:0 2px 8px rgba(0,0,0,.06)}}
    section h2{{font-size:16px;margin-bottom:14px;padding-bottom:8px;border-bottom:2px solid #e0e0e0;color:#1a1a2e}}
    table{{width:100%;border-collapse:collapse;font-size:13px}}
    th{{background:#1a1a2e;color:#fff;padding:8px 10px;text-align:left;font-size:12px}}
    td{{padding:7px 10px;border-bottom:1px solid #f0f0f0}}
    tr:nth-child(even) td{{background:#fafafa}}
    .pass{{color:#00c853;font-weight:700}} .fail{{color:#f44336;font-weight:700}}
    ul.recs{{list-style:none;padding:0}}
    ul.recs li{{padding:8px 10px 8px 32px;border-left:3px solid #00d4ff;margin-bottom:8px;background:#f5faff;position:relative;border-radius:0 6px 6px 0;font-size:13px}}
    ul.recs li::before{{content:"→";position:absolute;left:10px;color:#00d4ff;font-weight:700}}
    .hash-box{{background:#f5f5f5;font-family:monospace;font-size:11px;padding:8px 12px;border-radius:6px;word-break:break-all;color:#555;margin-top:8px}}
    footer{{text-align:center;color:#aaa;font-size:12px;margin-top:24px;padding:16px;border-top:1px solid #e0e0e0}}
    @media print{{body{{background:#fff}}.container{{padding:0}}}}
  </style>
</head>
<body>
<div class="container">
  <header>
    <h1>🔬⚖️ Quantum-Ethical AI Audit Report</h1>
    <p>CATERYA Tech — Quantum-Ethical AI AaaS &nbsp;|&nbsp; aryhharyanto@proton.me</p>
    <p style="margin-top:6px">Audit ID: <code style="color:#00d4ff">{aid[:16].upper()}</code>
       &nbsp;|&nbsp; Sector: <b>{sector}</b>
       &nbsp;|&nbsp; Generated: {ts} UTC</p>
  </header>

  <div class="cards">
    <div class="card">
      <div class="label">Overall Score</div>
      <div class="val"><span class="score-badge">{score}/100</span></div>
    </div>
    <div class="card">
      <div class="label">Risk Level</div>
      <div class="val"><span class="badge risk-badge">{risk}</span></div>
    </div>
    <div class="card">
      <div class="label">EU AI Act</div>
      <div class="val" style="font-size:14px">{comp.get("eu_ai_act_risk_level","N/A").replace("-"," ").title()}</div>
    </div>
    <div class="card">
      <div class="label">GDPR</div>
      <div class="val" style="font-size:14px">{bool_badge(comp.get("gdpr_compliant",False))}</div>
    </div>
    <div class="card">
      <div class="label">Bias Detected</div>
      <div class="val" style="font-size:14px">{"⚠ Yes" if bias.get("bias_detected") else "✓ No"}</div>
    </div>
    <div class="card">
      <div class="label">NIST AI RMF</div>
      <div class="val" style="font-size:16px">{comp.get("nist_ai_rmf_score",0):.0%}</div>
    </div>
  </div>

  {sim_section}

  <section>
    <h2>🔍 Bias & Fairness Analysis</h2>
    <table>
      <tr><th>Metric</th><th>Score</th><th>Threshold</th><th>Result</th></tr>
      <tr><td>Demographic Parity</td><td>{bias.get("demographic_parity",0):.3f}</td><td>≥ 0.75</td>
          <td class="{"pass" if bias.get("demographic_parity",0)>=0.75 else "fail"}">{"PASS" if bias.get("demographic_parity",0)>=0.75 else "FAIL"}</td></tr>
      <tr><td>Equalized Odds</td><td>{bias.get("equalized_odds",0):.3f}</td><td>≥ 0.75</td>
          <td class="{"pass" if bias.get("equalized_odds",0)>=0.75 else "fail"}">{"PASS" if bias.get("equalized_odds",0)>=0.75 else "FAIL"}</td></tr>
      <tr><td>Disparate Impact</td><td>{bias.get("disparate_impact",0):.3f}</td><td>≥ 0.80 (4/5 rule)</td>
          <td class="{"pass" if bias.get("disparate_impact",0)>=0.80 else "fail"}">{"PASS" if bias.get("disparate_impact",0)>=0.80 else "FAIL"}</td></tr>
      <tr><td>Individual Fairness</td><td>{bias.get("individual_fairness",0):.3f}</td><td>≥ 0.75</td>
          <td class="{"pass" if bias.get("individual_fairness",0)>=0.75 else "fail"}">{"PASS" if bias.get("individual_fairness",0)>=0.75 else "FAIL"}</td></tr>
      <tr><td>Group Fairness</td><td>{bias.get("group_fairness",0):.3f}</td><td>≥ 0.75</td>
          <td class="{"pass" if bias.get("group_fairness",0)>=0.75 else "fail"}">{"PASS" if bias.get("group_fairness",0)>=0.75 else "FAIL"}</td></tr>
    </table>
  </section>

  <section>
    <h2>🔐 Privacy Assessment</h2>
    <table>
      <tr><th>Metric</th><th>Value</th><th>Notes</th></tr>
      {row("k-Anonymity", privacy.get("k_anonymity","N/A"), "Min group size")}
      {row("Differential Privacy (ε)", f"{privacy.get('differential_privacy_epsilon',0):.3f}", "Target < 0.5")}
      {row("Data Minimization", f"{privacy.get('data_minimization_score',0):.2%}", "")}
      {row("Privacy Risk", privacy.get("privacy_risk","N/A").capitalize(), "")}
      <tr><td>GDPR</td><td colspan="2">{bool_badge(privacy.get("gdpr_compliant",False))}</td></tr>
      <tr><td>HIPAA</td><td colspan="2">{bool_badge(privacy.get("hipaa_compliant",False))}</td></tr>
    </table>
  </section>

  <section>
    <h2>⚖️ Regulatory Compliance</h2>
    <table>
      <tr><th>Framework</th><th>Status</th><th>Detail</th></tr>
      {row("EU AI Act", comp.get("eu_ai_act_risk_level","N/A").replace("-"," ").title(),
           "Compliant" if comp.get("eu_ai_act_compliant") else "Conformity assessment required")}
      <tr><td>GDPR</td><td>{bool_badge(comp.get("gdpr_compliant",False))}</td><td>Art. 25 Privacy by Design</td></tr>
      {row("NIST AI RMF", f"{comp.get('nist_ai_rmf_score',0):.2%}", "Target ≥ 80%")}
      {row("Transparency", f"{comp.get('transparency_score',0):.2%}", "Explainability")}
    </table>
  </section>

  <section>
    <h2>📋 Recommendations</h2>
    <ul class="recs">{"".join(f"<li>{r}</li>" for r in recs)}</ul>
  </section>

  {cert_section}

  <section>
    <h2>🔒 Audit Integrity</h2>
    <p style="font-size:13px">This report is cryptographically anchored. The audit hash below can be verified on-chain.</p>
    <div class="hash-box">SHA-256 Audit Hash: {audit.get("audit_hash","N/A")}</div>
  </section>

  <footer>
    Quantum-Ethical AI AaaS by CATERYA Tech &nbsp;|&nbsp; cateryatech@proton.me &nbsp;|&nbsp; aryhharyanto@proton.me<br>
    Generated {ts} UTC &nbsp;|&nbsp; MIT License
  </footer>
</div>
</body>
</html>"""


# ─── JSON Export ──────────────────────────────────────────────────────────────

def export_json(audit: Dict, sim: Optional[Dict] = None, cert: Optional[Dict] = None) -> str:
    payload = {
        "report_type": "quantum_ethical_audit",
        "generated_at": datetime.utcnow().isoformat(),
        "issuer": "CATERYA Tech — Quantum-Ethical AI AaaS",
        "audit": audit,
    }
    if sim:
        payload["simulation"] = sim
    if cert:
        payload["certificate"] = cert
    return json.dumps(payload, indent=2, default=str)


# ─── CSV Export ───────────────────────────────────────────────────────────────

def export_csv(audit: Dict, sim: Optional[Dict] = None) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)

    w.writerow(["=== QUANTUM-ETHICAL AI AUDIT REPORT ==="])
    w.writerow(["Generated", datetime.utcnow().isoformat()])
    w.writerow(["Audit ID", audit.get("audit_id", "")])
    w.writerow(["Sector", audit.get("sector", "")])
    w.writerow([])

    w.writerow(["--- EXECUTIVE SUMMARY ---"])
    w.writerow(["Overall Score", audit.get("overall_score", "")])
    w.writerow(["Risk Level", audit.get("risk_level", "")])
    w.writerow([])

    if sim:
        w.writerow(["--- SIMULATION ---"])
        for k, v in sim.items():
            if not isinstance(v, (dict, list)):
                w.writerow([k, v])
        w.writerow([])

    bias = audit.get("bias", {})
    w.writerow(["--- BIAS METRICS ---"])
    for k, v in bias.items():
        w.writerow([k, v])
    w.writerow([])

    priv = audit.get("privacy", {})
    w.writerow(["--- PRIVACY METRICS ---"])
    for k, v in priv.items():
        w.writerow([k, v])
    w.writerow([])

    comp = audit.get("compliance", {})
    w.writerow(["--- COMPLIANCE ---"])
    for k, v in comp.items():
        if not isinstance(v, list):
            w.writerow([k, v])
    w.writerow([])

    w.writerow(["--- RECOMMENDATIONS ---"])
    for r in audit.get("recommendations", []):
        w.writerow([r])

    return buf.getvalue()


# ─── Markdown Export ──────────────────────────────────────────────────────────

def export_markdown(audit: Dict, sim: Optional[Dict] = None, cert: Optional[Dict] = None) -> str:
    score   = audit.get("overall_score", 0)
    risk    = audit.get("risk_level", "UNKNOWN")
    sector  = audit.get("sector", "general").capitalize()
    bias    = audit.get("bias", {})
    privacy = audit.get("privacy", {})
    comp    = audit.get("compliance", {})
    recs    = audit.get("recommendations", [])
    ts      = audit.get("timestamp", datetime.utcnow().isoformat())[:19]

    grade = "🥇 Gold" if score >= 80 else "🥈 Silver" if score >= 60 else "🥉 Bronze"

    sim_md = ""
    if sim:
        sim_md = f"""
## ⚛️ Quantum Simulation

| Parameter | Value |
|-----------|-------|
| Type | {sim.get("sim_type","N/A").upper()} |
| Qubits | {sim.get("n_qubits","N/A")} |
| Fidelity | {sim.get("fidelity",0):.4f} |
| Entanglement Entropy | {sim.get("entanglement_entropy",0):.4f} |
| Execution Time | {sim.get("execution_time_ms",0):.1f} ms |
"""

    cert_md = ""
    if cert:
        cert_md = f"""
## 🔗 Blockchain Certificate

| Field | Value |
|-------|-------|
| Status | {"Minted ✓" if cert.get("success") else "Not minted"} |
| Token ID | {cert.get("token_id","N/A")} |
| TX Hash | `{cert.get("tx_hash","N/A")}` |
| Network | {cert.get("network","N/A")} |
"""

    recs_md = "\n".join(f"{i}. {r}" for i, r in enumerate(recs, 1))

    return f"""# 🔬⚖️ Quantum-Ethical AI Audit Report

> **CATERYA Tech** — Quantum-Ethical AI AaaS | cateryatech@proton.me

| Field | Value |
|-------|-------|
| Audit ID | `{audit.get("audit_id","N/A")}` |
| Sector | {sector} |
| Timestamp | {ts} UTC |

---

## 📊 Executive Scorecard

| Metric | Value |
|--------|-------|
| **Overall Score** | **{score}/100** {grade} |
| **Risk Level** | **{risk}** |
| EU AI Act | {comp.get("eu_ai_act_risk_level","N/A").replace("-"," ").title()} |
| GDPR | {"✅ Compliant" if comp.get("gdpr_compliant") else "❌ Non-compliant"} |
| Bias Detected | {"⚠️ Yes" if bias.get("bias_detected") else "✅ No"} |
| NIST AI RMF | {comp.get("nist_ai_rmf_score",0):.2%} |

{sim_md}

## 🔍 Bias & Fairness

| Metric | Score | Pass? |
|--------|-------|-------|
| Demographic Parity | {bias.get("demographic_parity",0):.3f} | {"✅" if bias.get("demographic_parity",0)>=0.75 else "❌"} |
| Equalized Odds | {bias.get("equalized_odds",0):.3f} | {"✅" if bias.get("equalized_odds",0)>=0.75 else "❌"} |
| Disparate Impact | {bias.get("disparate_impact",0):.3f} | {"✅" if bias.get("disparate_impact",0)>=0.80 else "❌"} |
| Individual Fairness | {bias.get("individual_fairness",0):.3f} | {"✅" if bias.get("individual_fairness",0)>=0.75 else "❌"} |

## 🔐 Privacy

| Metric | Value |
|--------|-------|
| k-Anonymity | {privacy.get("k_anonymity","N/A")} |
| Differential Privacy (ε) | {privacy.get("differential_privacy_epsilon",0):.3f} |
| Privacy Risk | {privacy.get("privacy_risk","N/A").capitalize()} |
| GDPR | {"✅ Compliant" if privacy.get("gdpr_compliant") else "❌"} |
| HIPAA | {"✅ Compliant" if privacy.get("hipaa_compliant") else "❌"} |

## ⚖️ Compliance

| Framework | Status |
|-----------|--------|
| EU AI Act | {comp.get("eu_ai_act_risk_level","N/A").replace("-"," ").title()} |
| GDPR | {"✅" if comp.get("gdpr_compliant") else "❌"} |
| NIST AI RMF | {comp.get("nist_ai_rmf_score",0):.2%} |

## 📋 Recommendations

{recs_md}

{cert_md}

---

## 🔒 Audit Integrity

```
SHA-256 Hash: {audit.get("audit_hash","N/A")}
```

*Generated by Quantum-Ethical AI AaaS by CATERYA Tech*
"""


# ─── Dispatcher ───────────────────────────────────────────────────────────────

def export_report(
    fmt: str,
    audit: Dict[str, Any],
    sim: Optional[Dict] = None,
    cert: Optional[Dict] = None,
    branding: Optional[Dict] = None
) -> tuple[bytes, str, str]:
    """
    Master export dispatcher.
    Returns: (content_bytes, content_type, filename_extension)
    """
    audit_id = audit.get("audit_id", "report")[:12]
    sector   = audit.get("sector", "general")
    base     = f"ethical_audit_{sector}_{audit_id}"

    if fmt == "pdf":
        data = export_pdf(audit, sim, cert, branding)
        return data, "application/pdf", f"{base}.pdf"

    if fmt == "html":
        html = export_html(audit, sim, cert)
        return html.encode(), "text/html", f"{base}.html"

    if fmt == "json":
        js = export_json(audit, sim, cert)
        return js.encode(), "application/json", f"{base}.json"

    if fmt == "csv":
        cs = export_csv(audit, sim)
        return cs.encode(), "text/csv", f"{base}.csv"

    if fmt == "markdown":
        md = export_markdown(audit, sim, cert)
        return md.encode(), "text/markdown", f"{base}.md"

    raise ValueError(f"Unsupported format: {fmt}. Use: pdf / html / json / csv / markdown")
