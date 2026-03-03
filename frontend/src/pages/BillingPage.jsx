// frontend/src/pages/BillingPage.jsx
import { useState, useEffect } from "react";
import { useApi } from "../hooks/useApi";

const PLANS = [
  { tier: "free", name: "Free", price: 0, color: "#9e9e9e", features: ["5 simulations/mo", "Basic bias check", "JSON export", "Community support"] },
  { tier: "basic", name: "Basic", price: 29, color: "#42a5f5", badge: null, features: ["100 simulations/mo", "Full ethical audit", "HTML + MD export", "Email support (48hr)"] },
  { tier: "premium", name: "Premium", price: 99, color: "#ab47bc", badge: "⭐ Most Popular", features: ["Unlimited simulations", "All audit types + SHAP", "PDF + CSV export", "Blockchain NFT certs", "REST API access", "Multi-agent pipeline", "LLM analysis (Groq)", "Priority support (12hr)"] },
  { tier: "institutional", name: "Institutional", price: 499, color: "#ff7043", badge: "🏢 Enterprise", features: ["Everything in Premium", "Custom integrations", "SLA 99.9% uptime", "EU AI Act consulting", "White-label option", "Dedicated support", "Custom branding on reports"] },
];

const WALLETS = [
  { coin: "BTC", address: "bc1qxwq5uwlpmjcjcq8h0ylmvzjktu8mtpe33cslk8", icon: "₿" },
  { coin: "ETH", address: "0x44a0fc77b271d75dfc8a6f9a3320154a176b1e81", icon: "Ξ" },
  { coin: "SOL", address: "9GfH2m7foUKceYKV927EknXpK8HLnxqQzNevar1kPizU", icon: "◎" },
];

export default function BillingPage() {
  const { get, post, loading } = useApi();
  const [status, setStatus] = useState(null);
  const [payType, setPayType] = useState("stripe"); // stripe | crypto
  const [cryptoCoin, setCryptoCoin] = useState("ETH");
  const [cryptoInvoice, setCryptoInvoice] = useState(null);
  const [copiedWallet, setCopiedWallet] = useState("");

  useEffect(() => { get("/api/v1/billing/status").then(setStatus); }, []);

  const subscribe = async (tier) => {
    if (payType === "stripe") {
      const r = await post("/api/v1/billing/subscribe/stripe", { tier });
      if (r?.checkout_url) window.location.href = r.checkout_url;
    } else {
      const r = await post("/api/v1/billing/subscribe/crypto", { tier, currency: cryptoCoin });
      setCryptoInvoice(r);
    }
  };

  const copy = (text, key) => {
    navigator.clipboard.writeText(text);
    setCopiedWallet(key);
    setTimeout(() => setCopiedWallet(""), 2000);
  };

  return (
    <div>
      <h2 style={{ marginBottom: 4, color: "#1a1a2e" }}>💳 Billing & Plans</h2>
      {status && (
        <p style={{ color: "#888", marginBottom: 24, fontSize: 14 }}>
          Current plan: <b style={{ color: "#1a1a2e" }}>{status.plan_name}</b> |
          Simulations: <b>{status.sim_count_month}/{status.sim_limit === -1 ? "∞" : status.sim_limit}</b>
        </p>
      )}

      {/* Payment method toggle */}
      <div style={{ display: "flex", gap: 8, marginBottom: 24, alignItems: "center" }}>
        <span style={{ fontSize: 13, color: "#555" }}>Pay with:</span>
        {["stripe", "crypto"].map(t => (
          <button key={t} onClick={() => setPayType(t)} style={{
            padding: "6px 16px", borderRadius: 20, border: "2px solid",
            borderColor: payType === t ? "#00d4ff" : "#e0e0e0",
            background: payType === t ? "#e0faff" : "#fff",
            fontWeight: 600, fontSize: 13, cursor: "pointer"
          }}>
            {t === "stripe" ? "💳 Card" : "₿ Crypto"}
          </button>
        ))}
        {payType === "crypto" && (
          <select value={cryptoCoin} onChange={e => setCryptoCoin(e.target.value)}
            style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid #ddd", fontSize: 13 }}>
            <option value="ETH">ETH</option><option value="BTC">BTC</option>
            <option value="SOL">SOL</option><option value="USDT">USDT</option>
          </select>
        )}
      </div>

      {/* Plan cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 16, marginBottom: 32 }}>
        {PLANS.map(p => {
          const isCurrent = status?.tier === p.tier;
          return (
            <div key={p.tier} style={{
              background: "#fff", borderRadius: 12, padding: 24,
              border: `2px solid ${isCurrent ? p.color : "#e0e0e0"}`,
              boxShadow: isCurrent ? `0 4px 16px ${p.color}33` : "0 2px 8px rgba(0,0,0,.07)",
              position: "relative"
            }}>
              {p.badge && (
                <div style={{ position: "absolute", top: -12, left: "50%", transform: "translateX(-50%)", background: p.color, color: "#fff", padding: "3px 12px", borderRadius: 12, fontSize: 11, fontWeight: 700, whiteSpace: "nowrap" }}>
                  {p.badge}
                </div>
              )}
              <div style={{ fontSize: 18, fontWeight: 800, color: p.color }}>{p.name}</div>
              <div style={{ fontSize: 28, fontWeight: 800, margin: "8px 0" }}>
                {p.price === 0 ? "Free" : `$${p.price}`}
                {p.price > 0 && <span style={{ fontSize: 13, fontWeight: 400, color: "#888" }}>/mo</span>}
              </div>
              <ul style={{ listStyle: "none", padding: 0, margin: "12px 0 16px", fontSize: 12 }}>
                {p.features.map(f => <li key={f} style={{ padding: "3px 0", color: "#444" }}>✓ {f}</li>)}
              </ul>
              {isCurrent ? (
                <button disabled style={{ width: "100%", padding: 8, borderRadius: 8, background: "#f0f0f0", color: "#999", border: "none", fontWeight: 600, fontSize: 13 }}>
                  Current Plan ✓
                </button>
              ) : p.price > 0 ? (
                <button onClick={() => subscribe(p.tier)} disabled={loading} style={{ width: "100%", padding: 8, borderRadius: 8, background: p.color, color: "#fff", border: "none", fontWeight: 700, fontSize: 13, cursor: "pointer" }}>
                  {loading ? "..." : payType === "stripe" ? "Subscribe" : `Pay ${p.price} USD in ${cryptoCoin}`}
                </button>
              ) : (
                <button disabled style={{ width: "100%", padding: 8, borderRadius: 8, background: "#f5f5f5", color: "#aaa", border: "none", fontSize: 13 }}>
                  Always Free
                </button>
              )}
            </div>
          );
        })}
      </div>

      {/* Crypto invoice */}
      {cryptoInvoice && (
        <div style={{ background: "#fff", borderRadius: 10, padding: 20, marginBottom: 24, boxShadow: "0 2px 8px rgba(0,0,0,.07)", border: "1px solid #ff9800" }}>
          <h3 style={{ marginBottom: 12, color: "#e65100" }}>₿ Crypto Payment Invoice</h3>
          {cryptoInvoice.mock ? (
            <div>
              <p style={{ fontSize: 14, marginBottom: 12 }}>
                Send <b>${cryptoInvoice.amount_usd} USD worth of {cryptoInvoice.currency}</b> to:
              </p>
              <code style={{ background: "#f5f5f5", padding: "8px 12px", borderRadius: 6, fontSize: 13, display: "block", wordBreak: "break-all" }}>
                {cryptoInvoice.wallet_address}
              </code>
              <p style={{ fontSize: 12, color: "#888", marginTop: 8 }}>
                Memo: <b>{cryptoInvoice.memo}</b> | After payment: email receipt to <b>{cryptoInvoice.manual_upgrade_contact}</b>
              </p>
            </div>
          ) : (
            <div>
              <p>Amount: <b>{cryptoInvoice.pay_amount} {cryptoInvoice.pay_currency?.toUpperCase()}</b></p>
              <code style={{ background: "#f5f5f5", padding: "8px 12px", borderRadius: 6, fontSize: 13, display: "block", wordBreak: "break-all" }}>
                {cryptoInvoice.pay_address}
              </code>
              <p style={{ fontSize: 12, color: "#888", marginTop: 8 }}>Expires: {cryptoInvoice.expires_at}</p>
            </div>
          )}
        </div>
      )}

      {/* Direct crypto wallets */}
      <div style={{ background: "#fff", borderRadius: 10, padding: 20, boxShadow: "0 2px 8px rgba(0,0,0,.07)" }}>
        <h3 style={{ marginBottom: 4, fontSize: 15 }}>Direct Crypto Wallets (CATERYA Tech)</h3>
        <p style={{ fontSize: 12, color: "#888", marginBottom: 16 }}>
          Send any amount and email receipt to <a href="mailto:cateryatech@proton.me">cateryatech@proton.me</a>
        </p>
        {WALLETS.map(w => (
          <div key={w.coin} style={{ display: "flex", alignItems: "center", gap: 12, padding: "10px 0", borderBottom: "1px solid #f0f0f0" }}>
            <span style={{ width: 32, height: 32, borderRadius: "50%", background: "#f5f5f5", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 700 }}>{w.icon}</span>
            <span style={{ fontWeight: 600, width: 40 }}>{w.coin}</span>
            <code style={{ flex: 1, fontSize: 11, color: "#555", wordBreak: "break-all" }}>{w.address}</code>
            <button onClick={() => copy(w.address, w.coin)} style={{ padding: "4px 10px", borderRadius: 6, border: "1px solid #ddd", background: "#fff", fontSize: 11, cursor: "pointer" }}>
              {copiedWallet === w.coin ? "✅ Copied!" : "Copy"}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
