// frontend/src/pages/Dashboard.jsx
import { useState, useEffect } from "react";
import { useApi } from "../hooks/useApi";

function StatCard({ label, value, sub, color = "#00d4ff" }) {
  return (
    <div style={{
      background: "#fff", borderRadius: 10, padding: "20px 24px",
      boxShadow: "0 2px 8px rgba(0,0,0,.07)", borderTop: `3px solid ${color}`
    }}>
      <div style={{ fontSize: 28, fontWeight: 800, color }}>{value}</div>
      <div style={{ fontSize: 14, fontWeight: 600, color: "#1a1a2e", marginTop: 4 }}>{label}</div>
      {sub && <div style={{ fontSize: 12, color: "#888", marginTop: 2 }}>{sub}</div>}
    </div>
  );
}

export default function Dashboard() {
  const { get } = useApi();
  const [stats, setStats] = useState(null);
  const [simulations, setSimulations] = useState([]);
  const [audits, setAudits] = useState([]);

  useEffect(() => {
    get("/auth/me").then(setStats);
    get("/api/v1/simulate/history?limit=5").then(r => setSimulations(r?.simulations || []));
    get("/api/v1/audit").then(r => setAudits(r || []));
  }, []);

  return (
    <div>
      <h2 style={{ marginBottom: 20, color: "#1a1a2e" }}>Welcome back{stats ? `, ${stats.name}` : ""}!</h2>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 16, marginBottom: 28 }}>
        <StatCard label="Simulations This Month" value={stats?.sim_count_month ?? "—"} sub="resets monthly" color="#00d4ff" />
        <StatCard label="Audits Completed" value={audits.length} sub="ethical audit reports" color="#ab47bc" />
        <StatCard label="Current Plan" value={(stats?.tier || "free").toUpperCase()} sub="subscription tier" color="#ff7043" />
        <StatCard label="Avg Audit Score" value={audits.length ? Math.round(audits.reduce((s,a) => s + (a.score||0), 0)/audits.length) + "/100" : "—"} sub="ethics compliance" color="#00c853" />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
        <div style={{ background: "#fff", borderRadius: 10, padding: 20, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
          <h3 style={{ marginBottom: 12, color: "#1a1a2e", fontSize: 15 }}>Recent Simulations</h3>
          {simulations.length === 0 && <p style={{ color: "#aaa", fontSize: 13 }}>No simulations yet. Run your first one!</p>}
          {simulations.map(s => (
            <div key={s.id} style={{ padding: "8px 0", borderBottom: "1px solid #f0f0f0", display: "flex", justifyContent: "space-between", fontSize: 13 }}>
              <span><b>{s.type?.toUpperCase()}</b> — {s.status}</span>
              <span style={{ color: "#888" }}>{s.created_at?.slice(0,10)}</span>
            </div>
          ))}
        </div>

        <div style={{ background: "#fff", borderRadius: 10, padding: 20, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
          <h3 style={{ marginBottom: 12, color: "#1a1a2e", fontSize: 15 }}>Recent Audits</h3>
          {audits.length === 0 && <p style={{ color: "#aaa", fontSize: 13 }}>No audits yet. Simulations auto-trigger audits.</p>}
          {audits.slice(0, 5).map(a => (
            <div key={a.id} style={{ padding: "8px 0", borderBottom: "1px solid #f0f0f0", display: "flex", justifyContent: "space-between", fontSize: 13 }}>
              <span><b>{a.sector?.toUpperCase()}</b></span>
              <span style={{ fontWeight: 700, color: a.score >= 75 ? "#00c853" : a.score >= 60 ? "#ffab00" : "#f44336" }}>
                {a.score}/100
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
