import Link from "next/link";

import { LogoHeader } from "@looklib/ui";

import { AdminNav } from "./AdminNav";

export function AdminShell({
  children,
  title,
  subtitle,
  layout = "default",
  onLogout,
}: {
  children: React.ReactNode;
  title: string;
  subtitle?: string;
  layout?: "default" | "workbench";
  onLogout?: () => void;
}) {
  if (layout === "workbench") {
    return (
      <div className="ll-workbench-shell">
        <header className="ll-workbench-shell__header">
          <Link href="/admin" className="ll-workbench-shell__backlink">
            관리자 홈으로
          </Link>
          {onLogout ? (
            <button className="ll-button ll-button--secondary" onClick={onLogout}>
              로그아웃
            </button>
          ) : null}
        </header>
        <main className="ll-workbench-main">
          <div className="stack">
            <header className="stack-tight ll-workbench-page-header">
              <h1 className="page-title">{title}</h1>
              {subtitle ? <p className="page-subtitle">{subtitle}</p> : null}
            </header>
            {children}
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="ll-shell">
      <aside className="ll-sidebar">
        <div className="stack">
          <LogoHeader
            src="/looklib-logo.png"
            title="LookLib Admin"
            rightSlot={
              onLogout ? (
                <button className="ll-button ll-button--secondary" onClick={onLogout}>
                  로그아웃
                </button>
              ) : undefined
            }
          />
          <AdminNav />
        </div>
      </aside>
      <main className="ll-main">
        <div className="stack">
          <header className="stack-tight">
            <h1 className="page-title">{title}</h1>
            {subtitle ? <p className="page-subtitle">{subtitle}</p> : null}
          </header>
          {children}
        </div>
      </main>
    </div>
  );
}
