// frontend/src/pages/LoginPage.jsx
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const nav = useNavigate();

  const submit = async (e) => {
    e.preventDefault(); setError(""); setLoading(true);
    try { await login(email, password); nav("/dashboard"); }
    catch (e) { setError("Invalid credentials. Try: premium@demo.com with any password."); }
    finally { setLoading(false); }
  };

  return (
    <div style={{ minHeight: "100vh", background: "linear-gradient(135deg,#0a0a1a,#1a1a2e)", display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ background: "#fff", borderRadius: 14, padding: 40, width: 380, boxShadow: "0 20px 60px rgba(0,0,0,.4)" }}>
        <div style={{ textAlign: "center", marginBottom: 28 }}>
          <div style={{ fontSize: 36, marginBottom: 8 }}>🔬⚖️</div>
          <h1 style={{ fontSize: 20, fontWeight: 800, color: "#0a0a1a" }}>Quantum-Ethical AI AaaS</h1>
          <p style={{ fontSize: 12, color: "#888", marginTop: 4 }}>by CATERYA Tech</p>
        </div>
        {error && <div style={{ background: "#fff3e0", border: "1px solid #ff9800", borderRadius: 6, padding: "8px 12px", marginBottom: 16, fontSize: 13, color: "#e65100" }}>{error}</div>}
        <form onSubmit={submit}>
          {[["Email", email, setEmail, "email"], ["Password", password, setPassword, "password"]].map(([l, v, sv, t]) => (
            <div key={l} style={{ marginBottom: 14 }}>
              <label style={{ display: "block", fontSize: 12, fontWeight: 600, color: "#555", marginBottom: 4 }}>{l}</label>
              <input type={t} value={v} onChange={e => sv(e.target.value)} required
                style={{ width: "100%", padding: "9px 12px", borderRadius: 7, border: "1px solid #ddd", fontSize: 14 }} />
            </div>
          ))}
          <button type="submit" disabled={loading}
            style={{ width: "100%", padding: 11, background: "#00d4ff", color: "#0a0a1a", border: "none", borderRadius: 8, fontWeight: 800, fontSize: 15, cursor: "pointer", marginTop: 8 }}>
            {loading ? "Signing in..." : "Sign In →"}
          </button>
        </form>
        <p style={{ textAlign: "center", marginTop: 16, fontSize: 12, color: "#888" }}>
          Demo accounts: premium@demo.com | basic@demo.com | free@demo.com
        </p>
        <hr style={{ margin: "16px 0", border: "none", borderTop: "1px solid #eee" }} />
        <p style={{ textAlign: "center", fontSize: 11, color: "#aaa" }}>cateryatech@proton.me | aryhharyanto@proton.me</p>
      </div>
    </div>
  );
}
