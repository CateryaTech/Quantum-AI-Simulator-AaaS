// frontend/src/pages/CertificatesPage.jsx
import { useState, useEffect } from "react";
import { useApi } from "../hooks/useApi";

export default function CertificatesPage() {
  const { get, post, loading } = useApi();
  const [audits, setAudits] = useState([]);

  useEffect(() => { get("/api/v1/audit").then(r => setAudits(r || [])); }, []);

  const mint = async (auditId) => {
    const r = await post(`/api/v1/certify/${auditId}`, { recipient_address: "" });
    if (r?.success) alert(`Certificate minted! TX: ${r.tx_hash}`);
    else alert("Minting failed: " + (r?.error || "unknown error"));
  };

  const eligible = audits.filter(a => a.score >= 60);

  return (
    <div>
      <h2 style={{ marginBottom: 4 }}>🔗 Blockchain Certificates</h2>
      <p style={{ color: "#888", fontSize: 13, marginBottom: 20 }}>Mint NFT certificates for audits scoring ≥ 60/100. Requires Premium plan.</p>

      {eligible.length === 0 && <p style={{ color: "#aaa" }}>No eligible audits yet (score ≥ 60 required).</p>}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 16 }}>
        {eligible.map(a => {
          const grade = a.score >= 80 ? "🥇 Gold" : a.score >= 60 ? "🥈 Silver" : "🥉 Bronze";
          const color = a.score >= 80 ? "#ffd700" : a.score >= 60 ? "#c0c0c0" : "#cd7f32";
          return (
            <div key={a.id} style={{ background: "linear-gradient(135deg,#0a0a1a,#1a1a2e)", borderRadius: 12, padding: 20, border: `2px solid ${color}`, color: "#fff" }}>
              <div style={{ textAlign: "center", marginBottom: 12 }}>
                <div style={{ fontSize: 24 }}>{grade}</div>
                <div style={{ fontSize: 28, fontWeight: 800, color }}>{a.score}/100</div>
                <div style={{ fontSize: 12, color: "#aaa" }}>{a.sector?.toUpperCase()} Audit</div>
              </div>
              <div style={{ fontSize: 11, color: "#666", marginBottom: 12 }}>
                <div>ID: {a.id?.slice(0, 12)}...</div>
                <div>Date: {a.created_at?.slice(0, 10)}</div>
              </div>
              <button onClick={() => mint(a.id)} disabled={loading}
                style={{ width: "100%", padding: "8px", background: color, color: "#0a0a1a", border: "none", borderRadius: 8, fontWeight: 700, fontSize: 13, cursor: "pointer" }}>
                {loading ? "Minting..." : "🔗 Mint Certificate"}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
