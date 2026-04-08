import { LogoHeader } from "@looklib/ui";

import { AdminNav } from "./AdminNav";

export function AdminShell({
  children,
  title,
  subtitle,
  onLogout,
}: {
  children: React.ReactNode;
  title: string;
  subtitle: string;
  onLogout?: () => void;
}) {
  return (
    <div className="ll-shell">
      <aside className="ll-sidebar">
        <div className="stack">
          <LogoHeader
            src="/looklib-logo.png"
            title="LookLib Admin"
            rightSlot={onLogout ? <button className="ll-button ll-button--secondary" onClick={onLogout}>로그아웃</button> : undefined}
          />
          <AdminNav />
        </div>
      </aside>
      <main className="ll-main">
        <div className="stack">
          <header className="stack-tight">
            <h1 className="page-title">{title}</h1>
            <p className="page-subtitle">{subtitle}</p>
          </header>
          {children}
        </div>
      </main>
    </div>
  );
}
