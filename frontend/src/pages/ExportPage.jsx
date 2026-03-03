// frontend/src/pages/ExportPage.jsx
import { useState, useEffect } from "react";
import { useApi } from "../hooks/useApi";

export default function ExportPage() {
  const { get, loading } = useApi();
  const [audits, setAudits] = useState([]);
  const [formats, setFormats] = useState([]);
  const [selected, setSelected] = useState({ auditId: "", format: "json" });

  useEffect(() => {
    get("/api/v1/audit").then(r => setAudits(r || []));
    get("/api/v1/export/formats/available").then(r => setFormats(r?.formats || []));
  }, []);

  const download = async () => {
    if (!selected.auditId) return;
    const url = `/api/v1/export/${selected.auditId}?format=${selected.format}&include_simulation=true`;
    const token = localStorage.getItem("token");
    const resp = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
    if (!resp.ok) { alert("Export failed — check your plan tier"); return; }
    const blob = await resp.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `audit_report_${selected.auditId?.slice(0,8)}.${selected.format === "markdown" ? "md" : selected.format}`;
    a.click();
  };

  const fmt_icons = { pdf: "📄", html: "🌐", json: "{ }", csv: "📊", markdown: "📝" };

  return (
    <div>
      <h2 style={{ marginBottom: 4, color: "#1a1a2e" }}>📄 Export Reports</h2>
      <p style={{ color: "#888", marginBottom: 24, fontSize: 14 }}>Download audit reports in your preferred format. PDF requires Premium plan.</p>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
        <div style={{ background: "#fff", borderRadius: 10, padding: 24, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
          <h3 style={{ marginBottom: 16, fontSize: 15 }}>Select Report</h3>

          <div style={{ marginBottom: 16 }}>
            <label style={{ display: "block", fontSize: 12, fontWeight: 600, color: "#555", marginBottom: 6 }}>Audit Report</label>
            <select value={selected.auditId} onChange={e => setSelected(s => ({ ...s, auditId: e.target.value }))}
              style={{ width: "100%", padding: "8px 10px", borderRadius: 6, border: "1px solid #ddd", fontSize: 14 }}>
              <option value="">-- Select an audit --</option>
              {audits.map(a => <option key={a.id} value={a.id}>{a.sector?.toUpperCase()} — Score: {a.score} — {a.created_at?.slice(0,10)}</option>)}
            </select>
          </div>

          <div style={{ marginBottom: 20 }}>
            <label style={{ display: "block", fontSize: 12, fontWeight: 600, color: "#555", marginBottom: 8 }}>Export Format</label>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              {formats.map(f => (
                <button key={f.format} onClick={() => f.available && setSelected(s => ({ ...s, format: f.format }))}
                  disabled={!f.available}
                  style={{
                    padding: "10px 12px", borderRadius: 8, border: `2px solid ${selected.format === f.format ? "#00d4ff" : "#e0e0e0"}`,
                    background: selected.format === f.format ? "#e0faff" : f.available ? "#fff" : "#f5f5f5",
                    cursor: f.available ? "pointer" : "not-allowed", textAlign: "left",
                  }}>
                  <div style={{ fontSize: 16, marginBottom: 2 }}>{fmt_icons[f.format]} {f.label}</div>
                  <div style={{ fontSize: 10, color: f.available ? "#888" : "#bbb" }}>
                    {f.available ? f.description : `Requires ${f.tier.charAt(0).toUpperCase()+f.tier.slice(1)} plan 🔒`}
                  </div>
                </button>
              ))}
            </div>
          </div>

          <button onClick={download} disabled={loading || !selected.auditId}
            style={{ width: "100%", padding: 10, background: "#00d4ff", color: "#0a0a1a", border: "none", borderRadius: 8, fontWeight: 700, fontSize: 14, cursor: "pointer" }}>
            {loading ? "Generating..." : `⬇️ Download ${selected.format.toUpperCase()}`}
          </button>
        </div>

        <div style={{ background: "#fff", borderRadius: 10, padding: 24, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
          <h3 style={{ marginBottom: 12, fontSize: 15 }}>Format Guide</h3>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead><tr style={{ background: "#f5f7fa" }}>
              <th style={{ padding: "8px 10px", textAlign: "left" }}>Format</th>
              <th style={{ padding: "8px 10px", textAlign: "left" }}>Best For</th>
              <th style={{ padding: "8px 10px", textAlign: "left" }}>Plan</th>
            </tr></thead>
            <tbody>
              {[
                ["📄 PDF", "Executive reports, printing, compliance dossiers", "Premium"],
                ["🌐 HTML", "Web sharing, interactive view", "Basic"],
                ["📊 CSV", "Spreadsheet analysis, data teams", "Premium"],
                ["📝 Markdown", "Docs, GitHub, Notion", "Basic"],
                ["{ } JSON", "API integration, developers", "Free"],
              ].map(([f, b, p]) => (
                <tr key={f} style={{ borderBottom: "1px solid #f0f0f0" }}>
                  <td style={{ padding: "8px 10px" }}>{f}</td>
                  <td style={{ padding: "8px 10px", color: "#555" }}>{b}</td>
                  <td style={{ padding: "8px 10px" }}>
                    <span style={{ padding: "2px 8px", borderRadius: 10, fontSize: 10, fontWeight: 700, background: p === "Free" ? "#e8f5e9" : p === "Basic" ? "#e3f2fd" : "#f3e5f5", color: "#333" }}>{p}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
