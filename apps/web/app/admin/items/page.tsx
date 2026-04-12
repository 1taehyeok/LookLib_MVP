"use client";

import { useEffect, useMemo, useState } from "react";

import { Card, PrimaryButton, SecondaryButton, StatusBadge } from "@looklib/ui";

import { AdminGate } from "@/components/admin-gate";
import { AdminShell } from "@/components/admin-shell";
import { api, assetUrl, type ItemDto } from "@/lib/api";

export default function AdminItemsPage() {
  return (
    <AdminGate>
      {() => <ItemsContent />}
    </AdminGate>
  );
}

function ItemsContent() {
  const [items, setItems] = useState<ItemDto[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  async function refresh() {
    const nextItems = await api.adminItems();
    setItems(nextItems);
    setSelectedId((current) => current ?? nextItems[0]?.id ?? null);
  }

  useEffect(() => {
    refresh().catch(() => null);
  }, []);

  const selected = useMemo(() => items.find((item) => item.id === selectedId) ?? null, [items, selectedId]);

  return (
    <AdminShell title="아이템 관리" subtitle="크롤링 데이터를 매장 데이터처럼 보강하고 위치와 재고 상태를 수동으로 편집합니다.">
      <div className="section-grid">
        <Card title="카탈로그" eyebrow="CSV import">
          <table>
            <thead>
              <tr>
                <th>상품</th>
                <th>카테고리</th>
                <th>위치</th>
                <th>재고</th>
              </tr>
            </thead>
            <tbody>
              {items.slice(0, 24).map((item) => (
                <tr key={item.id} style={{ cursor: "pointer" }} onClick={() => setSelectedId(item.id)}>
                  <td>{item.sourceItemId}</td>
                  <td>{item.category}/{item.subCategory}</td>
                  <td>{item.displayZone ?? "-"} / {item.displayRack ?? "-"}</td>
                  <td>{item.availabilityStatus}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        <Card title="선택 아이템" eyebrow="location + stock">
          {selected ? (
            <div className="stack">
              <img className="hero-image" src={assetUrl(selected.localImageUrl)} alt={selected.sourceItemId} />
              <div>{selected.sourceItemId}</div>
              <StatusBadge
                label={selected.availabilityStatus ?? "available"}
                tone={selected.availabilityStatus === "out" ? "danger" : selected.availabilityStatus === "low" ? "warning" : "success"}
              />
              <div className="inline-actions">
                <PrimaryButton onClick={async () => { await api.updateItemStatus(selected.id, { availabilityStatus: "available", note: "admin-ui" }); await refresh(); }}>정상</PrimaryButton>
                <SecondaryButton onClick={async () => { await api.updateItemStatus(selected.id, { availabilityStatus: "low", note: "admin-ui" }); await refresh(); }}>부족</SecondaryButton>
                <SecondaryButton onClick={async () => { await api.updateItemStatus(selected.id, { availabilityStatus: "out", note: "admin-ui" }); await refresh(); }}>품절</SecondaryButton>
              </div>
              <PrimaryButton
                onClick={async () => {
                  await api.updateItemLocation(selected.id, {
                    displayZone: `${selected.category.toUpperCase()}-Zone`,
                    displayRack: `R-${selected.sourceItemId.slice(-2)}`,
                    displayNote: "updated by admin",
                  });
                  await refresh();
                }}
              >
                위치 갱신
              </PrimaryButton>
            </div>
          ) : (
            <p>아이템을 선택해 주세요.</p>
          )}
        </Card>
      </div>
    </AdminShell>
  );
}
