import Link from "next/link";
import { Card, LogoHeader, PageShell, PrimaryButton, SecondaryButton } from "@looklib/ui";

export default function HomePage() {
  return (
    <PageShell
      sidebar={
        <div className="stack">
          <LogoHeader title="LookLib MVP" subtitle="관리자와 태블릿 흐름을 한 저장소에서 운영합니다." />
          <Card title="Source Of Truth" eyebrow="Stage 1 aligned">
            <p style={{ margin: 0, lineHeight: 1.6 }}>
              FastAPI + PostgreSQL + Next.js, 로컬 이미지 자산화, 위치 조회 이벤트, POS fixture 기반 attribution candidate까지 한 번에 검증하는 MVP입니다.
            </p>
          </Card>
        </div>
      }
    >
      <div className="page-grid">
        <Card title="Admin Web" eyebrow="/admin">
          <p>대시보드, 아이템 정보 보강, 코디 등록, 노출 우선순위, 재고 알림, 인사이트를 한 화면 흐름으로 제공합니다.</p>
          <Link href="/admin">
            <PrimaryButton>관리자 페이지 열기</PrimaryButton>
          </Link>
        </Card>
        <Card title="Tablet Web" eyebrow="/tablet">
          <p>코디 탐색, mood/TPO 필터, 코디 상세, 매장 위치 보기, 관심/평가 CTA를 태블릿 우선 UX로 제공합니다.</p>
          <Link href="/tablet">
            <SecondaryButton>태블릿 페이지 열기</SecondaryButton>
          </Link>
        </Card>
      </div>
    </PageShell>
  );
}
