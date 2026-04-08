"use client";

import { useEffect, useMemo, useState } from "react";

import { Card, PrimaryButton, StatusBadge, TagChip } from "@looklib/ui";

import { AdminGate } from "@/components/admin-gate";
import { AdminShell } from "@/components/admin-shell";
import { api, type ItemDto, type OutfitListItemDto } from "@/lib/api";

export default function AdminOutfitsPage() {
  return (
    <AdminGate>
      {() => <OutfitsContent />}
    </AdminGate>
  );
}

function OutfitsContent() {
  const [items, setItems] = useState<ItemDto[]>([]);
  const [outfits, setOutfits] = useState<OutfitListItemDto[]>([]);
  const [title, setTitle] = useState("Pilot Look");
  const [topItemId, setTopItemId] = useState("");
  const [bottomItemId, setBottomItemId] = useState("");
  const [outerItemId, setOuterItemId] = useState("");

  async function refresh() {
    const [nextItems, nextOutfits] = await Promise.all([api.adminItems(), api.adminOutfits()]);
    setItems(nextItems);
    setOutfits(nextOutfits);
    setTopItemId((value) => value || nextItems.find((item) => item.category === "top")?.id || "");
    setBottomItemId((value) => value || nextItems.find((item) => item.category === "bottom")?.id || "");
    setOuterItemId((value) => value || nextItems.find((item) => item.category === "outer")?.id || "");
  }

  useEffect(() => {
    refresh().catch(() => null);
  }, []);

  const byCategory = useMemo(() => ({
    top: items.filter((item) => item.category === "top"),
    bottom: items.filter((item) => item.category === "bottom"),
    outer: items.filter((item) => item.category === "outer"),
  }), [items]);

  return (
    <AdminShell title="코디 빌더" subtitle="상의 1, 하의 1, 아우터 0~1 규칙으로 코디를 생성하고 공개합니다.">
      <div className="section-grid">
        <Card title="새 코디" eyebrow="flexible metadata">
          <div className="field-grid">
            <input aria-label="outfit-title" value={title} onChange={(event) => setTitle(event.target.value)} />
            <select aria-label="top-item" value={topItemId} onChange={(event) => setTopItemId(event.target.value)}>
              {byCategory.top.map((item) => <option key={item.id} value={item.id}>{item.sourceItemId} / {item.subCategory}</option>)}
            </select>
            <select aria-label="bottom-item" value={bottomItemId} onChange={(event) => setBottomItemId(event.target.value)}>
              {byCategory.bottom.map((item) => <option key={item.id} value={item.id}>{item.sourceItemId} / {item.subCategory}</option>)}
            </select>
            <select aria-label="outer-item" value={outerItemId} onChange={(event) => setOuterItemId(event.target.value)}>
              {byCategory.outer.map((item) => <option key={item.id} value={item.id}>{item.sourceItemId} / {item.subCategory}</option>)}
            </select>
            <PrimaryButton
              data-testid="create-outfit-button"
              onClick={async () => {
                await api.createOutfit({
                  title,
                  topItemId,
                  bottomItemId,
                  outerItemId,
                  priorityRank: outfits.length + 1,
                  metadata: { flexible: true, version: 1 },
                });
                setTitle("Pilot Look");
                await refresh();
              }}
            >
              코디 저장
            </PrimaryButton>
          </div>
        </Card>
        <Card title="코디 라이브러리" eyebrow="draft + published">
          <div className="stack">
            {outfits.map((outfit) => (
              <div key={outfit.id} className="row-between">
                <div className="stack-tight">
                  <strong>{outfit.title}</strong>
                  <div className="chip-row">
                    {outfit.summaryTags.map((tag) => <TagChip key={tag} label={tag} />)}
                  </div>
                </div>
                <div className="inline-actions">
                  <StatusBadge label={outfit.status} tone={outfit.status === "published" ? "success" : "neutral"} />
                  {outfit.status !== "published" ? <PrimaryButton onClick={async () => { await api.publishOutfit(outfit.id); await refresh(); }}>공개</PrimaryButton> : null}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </AdminShell>
  );
}
