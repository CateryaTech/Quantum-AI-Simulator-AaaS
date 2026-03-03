// frontend/src/pages/PipelinePage.jsx
import { useState } from "react";
import { useApi } from "../hooks/useApi";

export default function PipelinePage() {
  const { post, loading } = useApi();
  const [form, setForm] = useState({ sim_type: "qaoa", sector: "finance", n_qubits: 4, gamma: 0.5, beta: 0.3, auto_certify: false });
  const [result, setResult] = useState(null);
  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const run = async () => {
    const r = await post("/api/v1/pipeline/quick", {
      sim_type: form.sim_type, sector: form.sector,
      sim_params: { n_qubits: form.n_qubits, gamma: form.gamma, beta: form.beta },
      auto_certify: form.auto_certify,
    });
    setResult(r);
  };

  const sel = (label, k, opts) => (
    <div style={{ marginBottom: 12 }}>
      <label style={{ display: "block", fontSize: 12, fontWeight: 600, color: "#555", marginBottom: 4 }}>{label}</label>
      <select value={form[k]} onChange={e => set(k, e.target.value)}
        style={{ width: "100%", padding: "8px 10px", borderRadius: 6, border: "1px solid #ddd", fontSize: 14 }}>
        {opts.map(o => <option key={o.v} value={o.v}>{o.l}</option>)}
      </select>
    </div>
  );

  return (
    <div>
      <h2 style={{ marginBottom: 4 }}>🤖 Multi-Agent Pipeline</h2>
      <p style={{ color: "#888", fontSize: 13, marginBottom: 20 }}>Autonomous workflow: Simulate → Audit → LLM Analysis → Certificate → Report. Requires Premium plan.</p>

      <div style={{ display: "grid", gridTemplateColumns: "320px 1fr", gap: 24 }}>
        <div style={{ background: "#fff", borderRadius: 10, padding: 24, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
          <h3 style={{ marginBottom: 16, fontSize: 15 }}>Configure Pipeline</h3>
          {sel("Simulation Type", "sim_type", [{ v: "qaoa", l: "QAOA" }, { v: "quantum_nn", l: "Quantum NN" }, { v: "vqe", l: "VQE" }])}
          {sel("Sector", "sector", [{ v: "finance", l: "Finance" }, { v: "healthcare", l: "Healthcare" }, { v: "defi", l: "DeFi" }])}
          <div style={{ marginBottom: 12 }}>
            <label style={{ display: "block", fontSize: 12, fontWeight: 600, color: "#555", marginBottom: 4 }}>Qubits (max 6 for quick mode)</label>
            <input type="number" value={form.n_qubits} min={2} max={6} onChange={e => set("n_qubits", +e.target.value)}
              style={{ width: "100%", padding: "8px 10px", borderRadius: 6, border: "1px solid #ddd", fontSize: 14 }} />
          </div>
          <div style={{ display: "flex", gap: 8, marginBottom: 16, alignItems: "center" }}>
            <input type="checkbox" id="cert" checked={form.auto_certify} onChange={e => set("auto_certify", e.target.checked)} />
            <label htmlFor="cert" style={{ fontSize: 13 }}>🔗 Auto-mint certificate (if score ≥ 60)</label>
          </div>
          <button onClick={run} disabled={loading} style={{ width: "100%", padding: 10, background: "linear-gradient(135deg,#ab47bc,#00d4ff)", color: "#fff", border: "none", borderRadius: 8, fontWeight: 700, fontSize: 14, cursor: "pointer" }}>
            {loading ? "🤖 Running pipeline..." : "🚀 Run Full Pipeline"}
          </button>
        </div>

        <div style={{ background: "#fff", borderRadius: 10, padding: 24, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
          <h3 style={{ marginBottom: 16, fontSize: 15 }}>Pipeline Result</h3>
          {!result && (
            <div style={{ color: "#aaa", fontSize: 13 }}>
              <p>Pipeline stages:</p>
              {["🔬 Quantum Simulation", "⚖️ Ethical Audit (auto)", "🤖 LLM Analysis (Groq Mixtral)", "🔗 Blockchain Certificate (if score ≥ 60)", "📄 Structured Report"].map((s,i) => (
                <div key={i} style={{ padding: "6px 0", borderBottom: "1px solid #f0f0f0" }}>{s}</div>
              ))}
            </div>
          )}
          {result && (
            <div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12, marginBottom: 16 }}>
                {[["Score", result.audit?.overall_score + "/100"], ["Risk", result.audit?.risk_level], ["Certificate", result.certificate ? "✅ Minted" : "—"]].map(([l,v]) => (
                  <div key={l} style={{ background: "#f5f7fa", borderRadius: 8, padding: 12, textAlign: "center" }}>
                    <div style={{ fontSize: 18, fontWeight: 700 }}>{v}</div>
                    <div style={{ fontSize: 11, color: "#888" }}>{l}</div>
                  </div>
                ))}
              </div>
              {result.llm_analysis?.executive_summary && (
                <div style={{ background: "#f0f4ff", borderRadius: 8, padding: 14, marginBottom: 12 }}>
                  <b style={{ fontSize: 13 }}>🤖 AI Analysis:</b>
                  <p style={{ fontSize: 13, color: "#444", marginTop: 6 }}>{result.llm_analysis.executive_summary}</p>
                </div>
              )}
              {result.report?.action_items && (
                <div>
                  <b style={{ fontSize: 13 }}>Action Items:</b>
                  <ul style={{ paddingLeft: 20, marginTop: 6 }}>
                    {result.report.action_items.slice(0,3).map((a,i) => <li key={i} style={{ fontSize: 12, color: "#555", marginBottom: 4 }}>{a}</li>)}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
