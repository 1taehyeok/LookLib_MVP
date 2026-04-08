"use client";

import { useEffect, useState } from "react";

import { Card, PrimaryButton, StatusBadge } from "@looklib/ui";

import { AdminGate } from "@/components/admin-gate";
import { AdminShell } from "@/components/admin-shell";
import { api, type OutfitListItemDto } from "@/lib/api";

export default function AdminExposurePage() {
  return (
    <AdminGate>
      {() => <ExposureContent />}
    </AdminGate>
  );
}

function ExposureContent() {
  const [outfits, setOutfits] = useState<OutfitListItemDto[]>([]);

  useEffect(() => {
    api.adminOutfits().then(setOutfits).catch(() => null);
  }, []);

  return (
    <AdminShell title="노출 우선순위" subtitle="공개 코디의 우선순위를 조정해 태블릿 피드 순서를 관리합니다.">
      <Card title="Published queue" eyebrow="manual ordering">
        <div className="stack">
          {outfits.filter((outfit) => outfit.status === "published").map((outfit, index, list) => (
            <div key={outfit.id} className="row-between">
              <div><strong>{index + 1}. {outfit.title}</strong></div>
              <div className="inline-actions">
                <StatusBadge label="published" tone="success" />
                <PrimaryButton
                  disabled={index === 0}
                  onClick={async () => {
                    const next = [...list];
                    [next[index - 1], next[index]] = [next[index], next[index - 1]];
                    setOutfits(await api.reorderOutfits(next.map((entry) => entry.id)));
                  }}
                >
                  위로
                </PrimaryButton>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </AdminShell>
  );
}
