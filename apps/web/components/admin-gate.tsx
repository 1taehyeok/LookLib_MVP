"use client";

import { useEffect, useState } from "react";

import { Card, PrimaryButton } from "@looklib/ui";

import { getAdminToken, setAdminToken } from "@/lib/api";
import { useAdminAuth } from "@/lib/hooks";

export function AdminGate({ children }: { children(token: string): React.ReactNode }) {
  const { token, loading, error, setError, login, logout } = useAdminAuth();

  useEffect(() => {
    if (!token) {
      setAdminToken(getAdminToken());
    }
  }, [token]);

  if (loading) {
    return <div className="page-state">Loading admin session...</div>;
  }

  if (!token) {
    return <AdminLogin error={error} setError={setError} login={login} />;
  }

  return <>{children(token)}</>;
}

function AdminLogin({
  error,
  setError,
  login,
}: {
  error: string | null;
  setError: (value: string | null) => void;
  login: (username: string, password: string) => Promise<string>;
}) {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("looklib123");

  return (
    <div className="landing-page">
      <Card title="관리자 로그인" eyebrow="Local seeded account">
        <div className="field-grid login-panel">
          <input aria-label="admin-username" value={username} onChange={(event) => setUsername(event.target.value)} placeholder="username" />
          <input aria-label="admin-password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="password" />
          <PrimaryButton
            data-testid="admin-login-button"
            onClick={async () => {
              try {
                const token = await login(username, password);
                setAdminToken(token);
              } catch (caught) {
                setError(caught instanceof Error ? caught.message : "로그인에 실패했습니다.");
              }
            }}
          >
            로그인
          </PrimaryButton>
          <p className="helper-text">기본 계정: `admin / looklib123`</p>
          {error ? <p className="error-text">{error}</p> : null}
        </div>
      </Card>
    </div>
  );
}
