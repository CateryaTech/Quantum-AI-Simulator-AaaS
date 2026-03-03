// frontend/src/App.jsx
// Main React Application — Quantum-Ethical AI AaaS

import { useState } from "react";
import { Routes, Route, Link, useLocation, Navigate } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import SimulatePage from "./pages/SimulatePage";
import AuditPage from "./pages/AuditPage";
import CertificatesPage from "./pages/CertificatesPage";
import PipelinePage from "./pages/PipelinePage";
import BillingPage from "./pages/BillingPage";
import ExportPage from "./pages/ExportPage";
import LoginPage from "./pages/LoginPage";
import { useAuth } from "./hooks/useAuth";

const NAV = [
  { path: "/dashboard",    label: "📊 Dashboard",    tier: "free" },
  { path: "/simulate",     label: "🔬 Simulate",      tier: "free" },
  { path: "/audit",        label: "⚖️ Audits",         tier: "free" },
  { path: "/pipeline",     label: "🤖 Pipeline",      tier: "premium" },
  { path: "/certificates", label: "🔗 Certificates",  tier: "premium" },
  { path: "/export",       label: "📄 Export",        tier: "basic" },
  { path: "/billing",      label: "💳 Billing",       tier: "free" },
];

const TIER_BADGE = {
  free: null,
  basic: { label: "Basic+", color: "#42a5f5" },
  premium: { label: "Premium", color: "#ab47bc" },
  institutional: { label: "Pro", color: "#ff7043" },
};

export default function App() {
  const { user, loading } = useAuth();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(true);

  if (loading) return <div className="loading-screen">Loading...</div>;
  if (!user && location.pathname !== "/login") return <Navigate to="/login" />;

  return (
    <div style={{ display: "flex", minHeight: "100vh", fontFamily: "'Inter', sans-serif", background: "#f5f7fa" }}>
      {/* Sidebar */}
      {user && (
        <aside style={{
          width: sidebarOpen ? 240 : 64,
          background: "linear-gradient(180deg, #0a0a1a 0%, #1a1a2e 100%)",
          color: "#fff",
          padding: "20px 0",
          transition: "width 0.2s",
          flexShrink: 0,
          display: "flex",
          flexDirection: "column",
        }}>
          {/* Logo */}
          <div style={{ padding: "0 16px 20px", borderBottom: "1px solid #2a2a4a" }}>
            {sidebarOpen && (
              <>
                <div style={{ color: "#00d4ff", fontWeight: 800, fontSize: 16 }}>
                  🔬 Quantum-Ethical
                </div>
                <div style={{ color: "#aaa", fontSize: 11, marginTop: 2 }}>AI AaaS by CATERYA</div>
              </>
            )}
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              style={{ background: "none", border: "none", color: "#aaa", cursor: "pointer", marginTop: 8, fontSize: 18 }}
            >
              {sidebarOpen ? "◀" : "▶"}
            </button>
          </div>

          {/* Nav */}
          <nav style={{ flex: 1, padding: "16px 8px" }}>
            {NAV.map(item => {
              const badge = TIER_BADGE[item.tier];
              const isActive = location.pathname === item.path;
              const tierOrder = ["free","basic","premium","institutional"];
              const userTier = user?.tier || "free";
              const locked = tierOrder.indexOf(item.tier) > tierOrder.indexOf(userTier);

              return (
                <Link
                  key={item.path}
                  to={locked ? "/billing" : item.path}
                  style={{
                    display: "flex", alignItems: "center", gap: 10,
                    padding: "10px 12px", borderRadius: 8, marginBottom: 4,
                    textDecoration: "none",
                    color: locked ? "#555" : isActive ? "#00d4ff" : "#ccc",
                    background: isActive ? "rgba(0,212,255,0.1)" : "transparent",
                    fontSize: 14, fontWeight: isActive ? 600 : 400,
                    transition: "all 0.15s",
                  }}
                >
                  <span>{item.label}</span>
                  {sidebarOpen && badge && !locked && (
                    <span style={{
                      marginLeft: "auto", fontSize: 9, padding: "2px 6px",
                      borderRadius: 10, background: badge.color, color: "#fff",
                      fontWeight: 700
                    }}>{badge.label}</span>
                  )}
                  {sidebarOpen && locked && (
                    <span style={{ marginLeft: "auto", fontSize: 10, color: "#555" }}>🔒</span>
                  )}
                </Link>
              );
            })}
          </nav>

          {/* User info */}
          {sidebarOpen && user && (
            <div style={{ padding: "16px", borderTop: "1px solid #2a2a4a", fontSize: 12, color: "#aaa" }}>
              <div style={{ fontWeight: 600, color: "#fff" }}>{user.name}</div>
              <div>{user.email}</div>
              <div style={{ marginTop: 4 }}>
                <span style={{
                  padding: "2px 8px", borderRadius: 10, fontSize: 10, fontWeight: 700,
                  background: { free: "#333", basic: "#1565c0", premium: "#6a1b9a", institutional: "#bf360c" }[user.tier],
                  color: "#fff", textTransform: "uppercase"
                }}>{user.tier}</span>
              </div>
            </div>
          )}
        </aside>
      )}

      {/* Main content */}
      <main style={{ flex: 1, overflow: "auto" }}>
        {user && (
          <header style={{
            background: "#fff", padding: "12px 24px", borderBottom: "1px solid #e0e0e0",
            display: "flex", justifyContent: "space-between", alignItems: "center",
            position: "sticky", top: 0, zIndex: 100, boxShadow: "0 1px 4px rgba(0,0,0,.06)"
          }}>
            <h1 style={{ fontSize: 16, fontWeight: 600, color: "#1a1a2e", margin: 0 }}>
              {NAV.find(n => n.path === location.pathname)?.label || "Dashboard"}
            </h1>
            <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
              <span style={{ fontSize: 12, color: "#888" }}>
                {user.sim_count_month} sims this month
              </span>
              <Link to="/billing" style={{
                padding: "6px 14px", borderRadius: 6, fontSize: 12, fontWeight: 600,
                background: "#00d4ff", color: "#0a0a1a", textDecoration: "none"
              }}>
                {user.tier === "free" ? "⬆ Upgrade" : "Manage Plan"}
              </Link>
            </div>
          </header>
        )}

        <div style={{ padding: 24 }}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/simulate" element={<SimulatePage />} />
            <Route path="/audit/:id?" element={<AuditPage />} />
            <Route path="/pipeline" element={<PipelinePage />} />
            <Route path="/certificates" element={<CertificatesPage />} />
            <Route path="/export" element={<ExportPage />} />
            <Route path="/billing" element={<BillingPage />} />
            <Route path="/" element={<Navigate to="/dashboard" />} />
          </Routes>
        </div>
      </main>
    </div>
  );
}
