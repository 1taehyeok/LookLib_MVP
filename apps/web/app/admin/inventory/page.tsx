"use client";

import { useEffect, useMemo, useState } from "react";

import { Card, StatusBadge } from "@looklib/ui";

import { AdminGate } from "@/components/admin-gate";
import { AdminShell } from "@/components/admin-shell";
import { api, type ItemDto } from "@/lib/api";

export default function AdminInventoryPage() {
  return (
    <AdminGate>
      {() => <InventoryContent />}
    </AdminGate>
  );
}

function InventoryContent() {
  const [items, setItems] = useState<ItemDto[]>([]);
  useEffect(() => {
    api.adminItems().then(setItems).catch(() => null);
  }, []);
  const alerts = useMemo(() => items.filter((item) => item.availabilityStatus !== "available"), [items]);

  return (
    <AdminShell title="재고 알림" subtitle="수동 재고 상태를 기반으로 노출 중인 코디의 위험 신호를 확인합니다.">
      <Card title="Low / Out signals" eyebrow="manual inventory">
        <div className="stack">
          {alerts.map((item) => (
            <div key={item.id} className="row-between">
              <span>{item.sourceItemId} ({item.displayZone ?? "Unassigned"} / {item.displayRack ?? "Rack TBD"})</span>
              <StatusBadge label={item.availabilityStatus ?? "low"} tone={item.availabilityStatus === "out" ? "danger" : "warning"} />
            </div>
          ))}
          {alerts.length === 0 ? <p className="page-subtitle">현재 재고 알림이 없습니다.</p> : null}
        </div>
      </Card>
    </AdminShell>
  );
}
