import Link from "next/link";

import { Card, LogoHeader, PageShell, PrimaryButton, SecondaryButton } from "@looklib/ui";

export default function HomePage() {
  return (
    <PageShell
      sidebar={
        <div className="stack">
          <div className="stack-tight">
            <LogoHeader title="LookLib MVP" src="/looklib-logo.png" />
            <p className="page-subtitle">관리자와 태블릿 흐름을 하나의 로컬 환경에서 함께 검증하는 오프라인 패션 리테일 MVP입니다.</p>
          </div>
          <Card title="Source Of Truth" eyebrow="Stage 1 aligned">
            <p style={{ margin: 0, lineHeight: 1.6 }}>
              FastAPI + PostgreSQL + Next.js를 기준으로 로컬 이미지 자산, 위치 조회 이벤트, POS fixture 기반 attribution candidate까지 한 번에 검증하는 MVP입니다.
            </p>
          </Card>
        </div>
      }
    >
      <div className="page-grid">
        <Card title="Admin Web" eyebrow="/admin">
          <p>상품 정보 보강, 코디 생성, 노출 우선순위, 재고 알림, 인사이트를 관리자 화면에서 함께 운영합니다.</p>
          <Link href="/admin">
            <PrimaryButton>관리자 페이지 열기</PrimaryButton>
          </Link>
        </Card>
        <Card title="Tablet Web" eyebrow="/tablet">
          <p>코디 탐색, mood/TPO 필터, 코디 상세, 매장 위치 보기, 관심과 평점 CTA를 태블릿 중심 UX로 제공합니다.</p>
          <Link href="/tablet">
            <SecondaryButton>태블릿 페이지 열기</SecondaryButton>
          </Link>
        </Card>
      </div>
    </PageShell>
  );
}
