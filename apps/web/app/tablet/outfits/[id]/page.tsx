"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { Card, LogoHeader, PrimaryButton, SecondaryButton, TagChip } from "@looklib/ui";

import { api, assetUrl } from "@/lib/api";
import { useTabletSession } from "@/lib/hooks";

export default function TabletOutfitDetailPage() {
  const params = useParams<{ id: string }>();
  const sessionId = useTabletSession();
  const [outfit, setOutfit] = useState<{
    id: string;
    title: string;
    heroImageUrl: string | null;
    selectedResultImageUrl: string | null;
    summaryTags: string[];
    items: Array<{ role: "top" | "bottom" | "outer"; id: string; sourceItemId: string; subCategory: string; localImageUrl: string | null }>;
  } | null>(null);
  const [location, setLocation] = useState<{ displayZone: string | null; displayRack: string | null; displayNote: string | null } | null>(null);

  useEffect(() => {
    api.tabletOutfit(params.id).then(async (payload) => {
      setOutfit({
        id: payload.id,
        title: payload.title,
        heroImageUrl: payload.heroImageUrl,
        selectedResultImageUrl: payload.selectedResultImageUrl,
        summaryTags: payload.summaryTags,
        items: payload.items.map(({ role, item }) => ({
          role,
          id: item.id,
          sourceItemId: item.sourceItemId,
          subCategory: item.subCategory,
          localImageUrl: item.localImageUrl ?? item.imageUrl ?? null,
        })),
      });
      if (sessionId && payload.items[0]) {
        await api.createEvent({
          sessionId,
          outfitId: payload.id,
          itemId: payload.items[0].item.id,
          eventType: "outfit_open",
          eventValue: { source: "detail" },
        });
      }
    }).catch(() => null);
  }, [params.id, sessionId]);

  if (!outfit) {
    return <div className="tablet-shell">Loading outfit...</div>;
  }

  const primaryItem = outfit.items[0];

  return (
    <div className="tablet-shell stack">
      <LogoHeader src="/looklib-logo.png" title={outfit.title} rightSlot={<Link href="/tablet">피드로 돌아가기</Link>} />
      <img
        className="hero-image"
        alt={outfit.title}
        src={assetUrl(outfit.selectedResultImageUrl ?? outfit.heroImageUrl)}
        data-testid="outfit-detail-image"
      />
      <div>{outfit.summaryTags.map((tag) => <TagChip key={tag} label={tag} />)}</div>
      <Card title="구성 아이템" eyebrow="top / bottom / outer">
        <div className="stack">
          {outfit.items.map((item) => (
            <div key={item.id} className="row-between">
              <span>{item.role.toUpperCase()}</span>
              <span>{item.sourceItemId} / {item.subCategory}</span>
            </div>
          ))}
        </div>
      </Card>
      <div className="inline-actions">
        <PrimaryButton
          data-testid="location-cta-button"
          onClick={async () => {
            const payload = await api.itemLocation(primaryItem.id);
            setLocation(payload);
            if (sessionId) {
              await api.createEvent({ sessionId, outfitId: outfit.id, itemId: primaryItem.id, eventType: "location_lookup", eventValue: payload });
            }
          }}
        >
          매장 위치 보기
        </PrimaryButton>
        <SecondaryButton data-testid="interest-cta" onClick={() => sessionId ? api.createEvent({ sessionId, outfitId: outfit.id, itemId: primaryItem.id, eventType: "interest", eventValue: { value: true } }) : undefined}>
          관심
        </SecondaryButton>
        <SecondaryButton data-testid="rating-cta" onClick={() => sessionId ? api.createEvent({ sessionId, outfitId: outfit.id, itemId: primaryItem.id, eventType: "rating", eventValue: { score: 5 } }) : undefined}>
          5점
        </SecondaryButton>
      </div>
      {location ? (
        <div className="tablet-location-sheet" data-testid="location-result">
          <strong>{location.displayZone}</strong>
          <div>{location.displayRack}</div>
          <div>{location.displayNote}</div>
        </div>
      ) : null}
    </div>
  );
}
