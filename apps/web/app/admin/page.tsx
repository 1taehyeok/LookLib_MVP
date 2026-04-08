"use client";

import { useEffect, useState } from "react";

import { Card, StatusBadge, TagChip } from "@looklib/ui";

import { AdminGate } from "@/components/admin-gate";
import { AdminShell } from "@/components/admin-shell";
import { api, type InsightsSummaryDto } from "@/lib/api";

export default function AdminDashboardPage() {
  return (
    <AdminGate>
      {() => <DashboardContent />}
    </AdminGate>
  );
}

function DashboardContent() {
  const [summary, setSummary] = useState<InsightsSummaryDto | null>(null);

  useEffect(() => {
    api.insights().then(setSummary).catch(() => null);
  }, []);

  return (
    <AdminShell
      title="Dashboard"
      subtitle="코디 운영 현황, 재고 상태, 위치 조회 기반 파일럿 KPI를 한 화면에서 확인합니다."
    >
      <div className="metric-grid">
        <MetricCard label="공개 코디" value={summary?.publishedOutfitCount ?? 0} sublabel="published looks" />
        <MetricCard label="드래프트" value={summary?.draftOutfitCount ?? 0} sublabel="draft looks" />
        <MetricCard label="저재고" value={summary?.lowStockCount ?? 0} sublabel="manual stock" />
        <MetricCard label="기여 후보" value={summary?.attributionCandidateCount ?? 0} sublabel="30분 rule" />
      </div>
      <div className="section-grid">
        <Card title="이벤트 신호" eyebrow="behavior">
          <div className="stack">
            <div className="row-between"><span>위치 조회</span><strong>{summary?.locationLookupCount ?? 0}</strong></div>
            <div className="row-between"><span>관심</span><strong>{summary?.interestCount ?? 0}</strong></div>
            <div className="row-between"><span>평가</span><strong>{summary?.ratingCount ?? 0}</strong></div>
          </div>
        </Card>
        <Card title="MVP Rules" eyebrow="fixed for pilot">
          <div className="stack">
            <StatusBadge label="location_lookup primary CTA" tone="success" />
            <TagChip label="POS fixture within 30 min" />
            <TagChip label="single-store pilot" />
            <TagChip label="manual metadata + local images" />
          </div>
        </Card>
      </div>
    </AdminShell>
  );
}

function MetricCard({ label, value, sublabel }: { label: string; value: number; sublabel: string }) {
  return (
    <Card>
      <div className="metric-value">{value}</div>
      <div className="metric-label">{label}</div>
      <div className="helper-text">{sublabel}</div>
    </Card>
  );
}
