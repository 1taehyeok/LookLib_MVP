import type { ButtonHTMLAttributes, PropsWithChildren, ReactNode } from "react";

export function PageShell({
  title,
  subtitle,
  actions,
  sidebar,
  children,
}: PropsWithChildren<{ title?: string; subtitle?: string; actions?: ReactNode; sidebar?: ReactNode }>) {
  if (sidebar) {
    return (
      <div className="page-shell page-shell--split">
        <aside className="page-shell__sidebar">{sidebar}</aside>
        <main className="page-shell__content">{children}</main>
      </div>
    );
  }

  return (
    <div className="page-shell">
      <div className="page-shell__header">
        <div>
          {title ? <h1>{title}</h1> : null}
          {subtitle ? <p>{subtitle}</p> : null}
        </div>
        {actions ? <div className="page-shell__actions">{actions}</div> : null}
      </div>
      {children}
    </div>
  );
}

export function Card({
  title,
  eyebrow,
  children,
}: PropsWithChildren<{ title?: string; eyebrow?: string }>) {
  return (
    <section className="ll-card">
      {eyebrow ? <div className="ll-card__eyebrow">{eyebrow}</div> : null}
      {title ? <h2 className="ll-card__title">{title}</h2> : null}
      {children}
    </section>
  );
}

export function Button({
  children,
  variant = "primary",
  type = "button",
  ...props
}: PropsWithChildren<
  ButtonHTMLAttributes<HTMLButtonElement> & {
    variant?: "primary" | "secondary" | "ghost";
  }
>) {
  return (
    <button className={`ll-button ll-button--${variant}`} type={type} {...props}>
      {children}
    </button>
  );
}

export function TagChip({
  children,
  label,
  active = false,
}: PropsWithChildren<{ label?: string; active?: boolean }>) {
  return <span className={`ll-tag ${active ? "ll-tag--active" : ""}`}>{label ?? children}</span>;
}

export function StatusBadge({
  children,
  label,
  tone = "neutral",
}: PropsWithChildren<{ label?: string; tone?: "neutral" | "good" | "warn" | "bad" | "success" | "warning" | "danger" }>) {
  const normalizedTone =
    tone === "success" ? "good" : tone === "warning" ? "warn" : tone === "danger" ? "bad" : tone;
  return <span className={`ll-badge ll-badge--${normalizedTone}`}>{label ?? children}</span>;
}

export function LogoHeader({
  src,
  title,
  rightSlot,
}: {
  src: string;
  title: string;
  rightSlot?: ReactNode;
}) {
  return (
    <header className="ll-logo-header">
      <div className="ll-logo-header__brand">
        <img src={src} alt="LookLib logo" className="ll-logo-header__image" />
        <div>
          <span className="ll-logo-header__eyebrow">LOOKLIB</span>
          <strong>{title}</strong>
        </div>
      </div>
      {rightSlot ? <div>{rightSlot}</div> : null}
    </header>
  );
}

export function PrimaryButton(props: PropsWithChildren<ButtonHTMLAttributes<HTMLButtonElement>>) {
  return <Button variant="primary" {...props} />;
}

export function SecondaryButton(props: PropsWithChildren<ButtonHTMLAttributes<HTMLButtonElement>>) {
  return <Button variant="secondary" {...props} />;
}

export function GhostButton(props: PropsWithChildren<ButtonHTMLAttributes<HTMLButtonElement>>) {
  return <Button variant="ghost" {...props} />;
}
