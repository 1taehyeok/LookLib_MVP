import Link from "next/link";

const entries = [
  { href: "/admin", label: "Dashboard" },
  { href: "/admin/items", label: "Items" },
  { href: "/admin/outfits", label: "Outfit Builder" },
  { href: "/admin/exposure", label: "Exposure" },
  { href: "/admin/inventory", label: "Inventory" },
  { href: "/admin/insights", label: "Insights" },
];

export function AdminNav() {
  return (
    <nav className="stack-tight" aria-label="Admin navigation">
      {entries.map((entry) => (
        <Link key={entry.href} href={entry.href}>
          {entry.label}
        </Link>
      ))}
    </nav>
  );
}
