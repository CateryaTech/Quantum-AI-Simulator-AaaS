// frontend/src/hooks/useAuth.js
import { useState, useEffect, createContext, useContext } from "react";

const BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

export const AuthContext = createContext(null);

export function useAuth() {
  return useContext(AuthContext);
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) { setLoading(false); return; }
    fetch(`${BASE}/auth/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then(r => r.ok ? r.json() : null)
      .then(u => { setUser(u); setLoading(false); })
      .catch(() => { setLoading(false); });
  }, []);

  const login = async (email, password) => {
    const r = await fetch(`${BASE}/auth/token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
    if (!r.ok) throw new Error("Login failed");
    const { access_token } = await r.json();
    localStorage.setItem("token", access_token);
    const me = await fetch(`${BASE}/auth/me`, { headers: { Authorization: `Bearer ${access_token}` } }).then(r => r.json());
    setUser(me);
    return me;
  };

  const logout = () => { localStorage.removeItem("token"); setUser(null); };

  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>;
}
