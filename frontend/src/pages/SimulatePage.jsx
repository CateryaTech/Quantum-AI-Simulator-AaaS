// frontend/src/pages/SimulatePage.jsx
import { useState } from "react";
import { useApi } from "../hooks/useApi";

export default function SimulatePage() {
  const { post, loading } = useApi();
  const [form, setForm] = useState({ sim_type: "qaoa", n_qubits: 4, gamma: 0.5, beta: 0.3, molecule: "H2", layers: 2, sector: "finance", auto_audit: true });
  const [result, setResult] = useState(null);

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const submit = async () => {
    const endpoints = { qaoa: "/api/v1/simulate/qaoa", quantum_nn: "/api/v1/simulate/quantum-nn", vqe: "/api/v1/simulate/vqe" };
    const body = form.sim_type === "qaoa" ? { n_qubits: form.n_qubits, gamma: form.gamma, beta: form.beta, sector: form.sector, auto_audit: form.auto_audit }
      : form.sim_type === "vqe" ? { n_qubits: form.n_qubits, molecule: form.molecule, sector: form.sector, auto_audit: form.auto_audit }
      : { n_qubits: form.n_qubits, layers: form.layers, sector: form.sector, auto_audit: form.auto_audit };
    const r = await post(endpoints[form.sim_type], body);
    setResult(r);
  };

  const inp = (label, k, type = "number", props = {}) => (
    <div style={{ marginBottom: 12 }}>
      <label style={{ display: "block", fontSize: 12, fontWeight: 600, color: "#555", marginBottom: 4 }}>{label}</label>
      <input type={type} value={form[k]} onChange={e => set(k, type === "number" ? +e.target.value : e.target.value)}
        style={{ width: "100%", padding: "8px 10px", borderRadius: 6, border: "1px solid #ddd", fontSize: 14 }} {...props} />
    </div>
  );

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
    <div style={{ display: "grid", gridTemplateColumns: "340px 1fr", gap: 24 }}>
      <div style={{ background: "#fff", borderRadius: 10, padding: 24, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
        <h3 style={{ marginBottom: 16, color: "#1a1a2e" }}>⚛️ Configure Simulation</h3>
        {sel("Simulation Type", "sim_type", [{ v: "qaoa", l: "QAOA (Optimization)" }, { v: "quantum_nn", l: "Quantum Neural Network" }, { v: "vqe", l: "VQE (Chemistry)" }])}
        {sel("Industry Sector", "sector", [{ v: "finance", l: "Finance" }, { v: "healthcare", l: "Healthcare" }, { v: "defi", l: "DeFi" }, { v: "general", l: "General" }])}
        {inp("Number of Qubits", "n_qubits", "number", { min: 2, max: 20 })}
        {form.sim_type === "qaoa" && <>{inp("γ (Gamma)", "gamma", "number", { min: 0, max: 6.28, step: 0.01 })}{inp("β (Beta)", "beta", "number", { min: 0, max: 6.28, step: 0.01 })}</>}
        {form.sim_type === "vqe" && sel("Molecule", "molecule", [{ v: "H2", l: "Hydrogen (H₂)" }, { v: "LiH", l: "Lithium Hydride (LiH)" }, { v: "H2O", l: "Water (H₂O)" }])}
        {form.sim_type === "quantum_nn" && inp("Circuit Layers", "layers", "number", { min: 1, max: 10 })}
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 16 }}>
          <input type="checkbox" id="audit" checked={form.auto_audit} onChange={e => set("auto_audit", e.target.checked)} />
          <label htmlFor="audit" style={{ fontSize: 13 }}>⚖️ Auto-trigger ethical audit</label>
        </div>
        <button onClick={submit} disabled={loading} style={{ width: "100%", padding: "10px", background: "#00d4ff", color: "#0a0a1a", border: "none", borderRadius: 8, fontWeight: 700, fontSize: 15, cursor: "pointer" }}>
          {loading ? "Running..." : "🚀 Run Simulation"}
        </button>
      </div>

      <div style={{ background: "#fff", borderRadius: 10, padding: 24, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
        <h3 style={{ marginBottom: 16, color: "#1a1a2e" }}>📊 Results</h3>
        {!result && <p style={{ color: "#aaa" }}>Configure and run a simulation to see results.</p>}
        {result?.simulation && (
          <>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, marginBottom: 20 }}>
              {[["Fidelity", result.simulation.fidelity?.toFixed(4)],
                ["Entanglement S", result.simulation.entanglement_entropy?.toFixed(3)],
                ["⟨H⟩", result.simulation.expectation_values?.[0]?.toFixed(4)],
                ["Runtime", result.simulation.execution_time_ms?.toFixed(0) + "ms"]
              ].map(([l, v]) => (
                <div key={l} style={{ background: "#f5f7fa", borderRadius: 8, padding: "12px 14px", textAlign: "center" }}>
                  <div style={{ fontSize: 20, fontWeight: 700, color: "#00d4ff" }}>{v}</div>
                  <div style={{ fontSize: 11, color: "#888", marginTop: 2 }}>{l}</div>
                </div>
              ))}
            </div>
            {result.audit && (
              <div style={{ background: "#f0fff4", border: "1px solid #a5d6a7", borderRadius: 8, padding: 16 }}>
                <h4 style={{ margin: "0 0 10px", color: "#2e7d32" }}>⚖️ Ethical Audit (auto)</h4>
                <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
                  <span>Score: <b style={{ color: result.audit.overall_score >= 75 ? "#00c853" : "#ff5722" }}>{result.audit.overall_score}/100</b></span>
                  <span>Risk: <b>{result.audit.risk_level}</b></span>
                  <span>EU AI Act: <b>{result.audit.compliance?.eu_ai_act_risk_level?.replace("-"," ")}</b></span>
                  <span>GDPR: <b>{result.audit.compliance?.gdpr_compliant ? "✅" : "❌"}</b></span>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
