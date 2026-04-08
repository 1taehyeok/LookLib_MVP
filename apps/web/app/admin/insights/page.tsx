"use client";

import { useEffect, useState } from "react";

import { Card } from "@looklib/ui";

import { AdminGate } from "@/components/admin-gate";
import { AdminShell } from "@/components/admin-shell";
import { api, type InsightsSummaryDto } from "@/lib/api";

export default function AdminInsightsPage() {
  return (
    <AdminGate>
      {() => <InsightsContent />}
    </AdminGate>
  );
}

function InsightsContent() {
  const [summary, setSummary] = useState<InsightsSummaryDto | null>(null);

  useEffect(() => {
    api.insights().then(setSummary).catch(() => null);
  }, []);

  return (
    <AdminShell title="인사이트" subtitle="위치 조회와 POS fixture를 30분 이내로 연결한 파일럿 성공 지표를 확인합니다.">
      {summary ? (
        <div className="section-grid">
          <Card title="Attribution KPI" eyebrow="location_lookup + POS">
            <div className="metric-value" data-testid="attribution-count">{summary.attributionCandidateCount}</div>
            <p className="helper-text">위치 조회 후 30분 이내 POS fixture 구매를 기여 후보로 계산합니다.</p>
          </Card>
          <Card title="Stock health" eyebrow="operations">
            <div className="metric-value">{summary.lowStockCount}</div>
            <p className="helper-text">저재고 경고 아이템 수</p>
          </Card>
        </div>
      ) : (
        <p>로딩 중...</p>
      )}
    </AdminShell>
  );
}
