"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Card, LogoHeader, PrimaryButton, TagChip } from "@looklib/ui";

import { api, assetUrl } from "@/lib/api";
import { useTabletSession } from "@/lib/hooks";

type Tag = { id: string; slug: string; label: string };

export default function TabletPage() {
  const sessionId = useTabletSession();
  const [moods, setMoods] = useState<Tag[]>([]);
  const [outfits, setOutfits] = useState<
    Array<{ id: string; title: string; heroImageUrl: string | null; selectedResultImageUrl: string | null; summaryTags: string[] }>
  >([]);
  const [selectedMood, setSelectedMood] = useState<string | null>(null);

  useEffect(() => {
    api.tabletFilters().then((payload) => setMoods(payload.moods)).catch(() => null);
  }, []);

  useEffect(() => {
    api.tabletOutfits(selectedMood ? { mood: selectedMood } : undefined).then(async (payload) => {
      setOutfits(payload);
      if (sessionId) {
        await api.createEvent({ sessionId, eventType: "feed_view", eventValue: { mood: selectedMood } });
      }
    }).catch(() => null);
  }, [selectedMood, sessionId]);

  return (
    <div className="tablet-shell">
      <LogoHeader src="/looklib-logo.png" title="LookLib Tablet" rightSlot={<span>Touch-first feed</span>} />
      <div className="stack">
        <Card title="분위기 필터" eyebrow="mood">
          <div className="tablet-filter-row">
            {moods.slice(0, 8).map((mood) => (
              <button
                key={mood.id}
                className="ll-button ll-button--secondary"
                data-testid={`mood-filter-${mood.slug}`}
                onClick={async () => {
                  const next = selectedMood === mood.slug ? null : mood.slug;
                  setSelectedMood(next);
                  if (sessionId) {
                    await api.createEvent({ sessionId, eventType: "filter_apply", eventValue: { mood: next } });
                  }
                }}
              >
                #{mood.label}
              </button>
            ))}
          </div>
        </Card>
        <div className="tablet-feed">
          {outfits.map((outfit) => (
            <article key={outfit.id} className="tablet-card">
              <img alt={outfit.title} src={assetUrl(outfit.selectedResultImageUrl ?? outfit.heroImageUrl)} />
              <h3>{outfit.title}</h3>
              <div>
                {outfit.summaryTags.map((tag) => <TagChip key={tag} label={tag} />)}
              </div>
              <Link href={`/tablet/outfits/${outfit.id}`} data-testid={`outfit-card-${outfit.id}`}>
                <PrimaryButton>상세 보기</PrimaryButton>
              </Link>
            </article>
          ))}
        </div>
      </div>
    </div>
  );
}
