"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import { api, getAdminToken, getTabletSessionId, setAdminToken, setTabletSessionId } from "./api";

export function useAdminAuth() {
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setToken(getAdminToken());
    setLoading(false);
  }, []);

  const login = useCallback(async (username: string, password: string) => {
    const result = await api.login(username, password);
    setAdminToken(result.token);
    setToken(result.token);
    setError(null);
    return result.token;
  }, []);

  const logout = useCallback(() => {
    setAdminToken(null);
    setToken(null);
  }, []);

  return { token, loading, error, setError, login, logout };
}

export function useTabletSession() {
  const [sessionId, setSessionId] = useState<string | null>(null);

  useEffect(() => {
    const existing = getTabletSessionId();
    if (existing) {
      setSessionId(existing);
      return;
    }
    api.tabletSession("tablet").then((result) => {
      setTabletSessionId(result.sessionId);
      setSessionId(result.sessionId);
    });
  }, []);

  return sessionId;
}

export function useToggleSet(initial: string[] = []) {
  const [values, setValues] = useState<string[]>(initial);
  const toggle = useCallback((value: string) => {
    setValues((current) => (current.includes(value) ? current.filter((entry) => entry !== value) : [...current, value]));
  }, []);
  const clear = useCallback(() => setValues([]), []);
  return useMemo(() => ({ values, toggle, clear }), [values, toggle, clear]);
}
