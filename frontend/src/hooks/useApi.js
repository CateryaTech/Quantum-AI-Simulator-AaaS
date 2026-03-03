// frontend/src/hooks/useApi.js
import { useState, useCallback } from "react";

const BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

export function useApi() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const request = useCallback(async (method, path, body) => {
    setLoading(true); setError(null);
    try {
      const token = localStorage.getItem("token");
      const resp = await fetch(`${BASE}${path}`, {
        method,
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        ...(body ? { body: JSON.stringify(body) } : {}),
      });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || `HTTP ${resp.status}`);
      }
      return await resp.json();
    } catch (e) {
      setError(e.message);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    get:    useCallback((path) => request("GET", path), [request]),
    post:   useCallback((path, body) => request("POST", path, body), [request]),
    put:    useCallback((path, body) => request("PUT", path, body), [request]),
    del:    useCallback((path) => request("DELETE", path), [request]),
    loading, error,
  };
}
