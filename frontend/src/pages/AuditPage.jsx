// frontend/src/pages/AuditPage.jsx
import { useState, useEffect } from "react";
import { useParams, Link } from "react-router-dom";
import { useApi } from "../hooks/useApi";

export default function AuditPage() {
  const { id } = useParams();
  const { get } = useApi();
  const [audits, setAudits] = useState([]);
  const [selected, setSelected] = useState(null);

  useEffect(() => { get("/api/v1/audit").then(r => setAudits(r || [])); }, []);
  useEffect(() => { if (id) get(`/api/v1/audit/${id}`).then(setSelected); }, [id]);

  const scoreColor = s => s >= 75 ? "#00c853" : s >= 60 ? "#ffab00" : "#f44336";

  if (selected) return (
    <div>
      <Link to="/audit" style={{ color: "#00d4ff", fontSize: 13, marginBottom: 16, display: "inline-block" }}>← All Audits</Link>
      <div style={{ background: "#fff", borderRadius: 10, padding: 24, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 20 }}>
          <div>
            <h2 style={{ margin: 0 }}>Audit Report</h2>
            <code style={{ fontSize: 12, color: "#888" }}>{selected.audit_id}</code>
          </div>
          <div style={{ textAlign: "right" }}>
            <div style={{ fontSize: 32, fontWeight: 800, color: scoreColor(selected.overall_score) }}>{selected.overall_score}/100</div>
            <div style={{ fontSize: 12, fontWeight: 700, color: scoreColor(selected.overall_score) }}>{selected.risk_level}</div>
          </div>
        </div>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 20 }}>
          {[["Sector", selected.sector?.toUpperCase()], ["EU AI Act", selected.compliance?.eu_ai_act_risk_level?.replace("-"," ").replace(/\b\w/g,c=>c.toUpperCase())],
            ["GDPR", selected.compliance?.gdpr_compliant ? "✅ Yes" : "❌ No"], ["Bias Detected", selected.bias?.bias_detected ? "⚠️ Yes" : "✅ No"]
          ].map(([l,v]) => (
            <div key={l} style={{ background: "#f5f7fa", borderRadius: 8, padding: "8px 14px" }}>
              <div style={{ fontSize: 10, color: "#888", textTransform: "uppercase" }}>{l}</div>
              <div style={{ fontSize: 14, fontWeight: 600 }}>{v}</div>
            </div>
          ))}
        </div>
        <h4>Recommendations</h4>
        <ul style={{ paddingLeft: 20 }}>
          {selected.recommendations?.map((r, i) => <li key={i} style={{ marginBottom: 6, fontSize: 13 }}>{r}</li>)}
        </ul>
        <div style={{ marginTop: 16 }}>
          <Link to={`/export?audit=${selected.audit_id}`} style={{ padding: "8px 16px", background: "#00d4ff", color: "#0a0a1a", borderRadius: 8, fontWeight: 700, fontSize: 13, textDecoration: "none" }}>
            📄 Export Report
          </Link>
        </div>
      </div>
    </div>
  );

  return (
    <div>
      <h2 style={{ marginBottom: 20 }}>⚖️ Audit Reports</h2>
      {audits.length === 0 && <p style={{ color: "#aaa" }}>No audits yet. Run a simulation with auto-audit enabled.</p>}
      <div style={{ display: "grid", gap: 12 }}>
        {audits.map(a => (
          <Link key={a.id} to={`/audit/${a.id}`} style={{ textDecoration: "none", display: "flex", justifyContent: "space-between", alignItems: "center", background: "#fff", borderRadius: 10, padding: "16px 20px", boxShadow: "0 2px 8px rgba(0,0,0,.07)", borderLeft: `4px solid ${scoreColor(a.score)}` }}>
            <div>
              <div style={{ fontWeight: 700, color: "#1a1a2e" }}>{a.sector?.toUpperCase()} Audit</div>
              <div style={{ fontSize: 12, color: "#888" }}>{a.created_at?.slice(0,10)}</div>
            </div>
            <div style={{ fontWeight: 800, fontSize: 22, color: scoreColor(a.score) }}>{a.score}/100</div>
          </Link>
        ))}
      </div>
    </div>
  );
}
