import Link from "next/link";

const entries = [
  { href: "/admin", label: "관리자 홈" },
  { href: "/admin/items", label: "상품 관리" },
  { href: "/admin/outfits", label: "코디 이미지 생성" },
  { href: "/admin/exposure", label: "노출 관리" },
  { href: "/admin/inventory", label: "재고 알림" },
  { href: "/admin/insights", label: "인사이트" },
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
