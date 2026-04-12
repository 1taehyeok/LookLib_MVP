"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import { Card, GhostButton, PrimaryButton, SecondaryButton, StatusBadge, TagChip } from "@looklib/ui";

import { AdminGate } from "@/components/admin-gate";
import { AdminShell } from "@/components/admin-shell";
import {
  api,
  assetUrl,
  type ComposePreviewResponse,
  type ItemDto,
  type OutfitGeneratedResultDto,
  type OutfitListItemDto,
  type OutfitModelSettings,
} from "@/lib/api";

type SlotRole = "top" | "bottom" | "outer";
type BuilderTab = "builder" | "library";
type Filters = {
  category: SlotRole;
  gender: "all" | ItemDto["gender"];
  mood: string;
  tpo: string;
  colorTone: string;
};
type TagLike = { kind?: "mood" | "tpo"; label: string; slug?: string };
type RecommendationCard = { item: ItemDto; reasons: string[]; role: SlotRole };
type ModelPreset = { id: string; name: string; settings: OutfitModelSettings };
type OutfitWorkbenchMetadata = {
  builderVersion?: number;
  workbenchMode?: string;
  modelSettings?: Partial<OutfitModelSettings>;
  modelSettingsSummary?: string;
  promptText?: string;
  generatedResults?: Array<Record<string, unknown>>;
  selectedResultId?: string | null;
  compositeImagePath?: string | null;
  outerState?: "selected" | "skipped" | "none";
};

const SLOT_ORDER: SlotRole[] = ["top", "bottom", "outer"];
const SLOT_LABELS: Record<SlotRole, string> = {
  top: "상의",
  bottom: "하의",
  outer: "아우터",
};
const DEFAULT_TITLE = "새 코디";
const EMPTY_SELECTION = { top: "", bottom: "", outer: "" };
const DEFAULT_FILTERS: Filters = { category: "top", gender: "all", mood: "all", tpo: "all", colorTone: "all" };
const DEFAULT_MODEL_SETTINGS: OutfitModelSettings = {
  gender: "female",
  pose: "front",
  background: "studio",
  styleTone: "basic",
};
const MODEL_SETTINGS_KEY = "looklib-outfit-model-settings";
const MODEL_PRESETS_KEY = "looklib-outfit-model-presets";
const ITEMS_PER_PAGE = 12;

export default function AdminOutfitsPage() {
  return <AdminGate>{() => <OutfitsContent />}</AdminGate>;
}

function OutfitsContent() {
  const skipResultResetRef = useRef(false);
  const [activeTab, setActiveTab] = useState<BuilderTab>("builder");
  const [items, setItems] = useState<ItemDto[]>([]);
  const [outfits, setOutfits] = useState<OutfitListItemDto[]>([]);
  const [title, setTitle] = useState(DEFAULT_TITLE);
  const [selectedIds, setSelectedIds] = useState(EMPTY_SELECTION);
  const [filters, setFilters] = useState<Filters>(DEFAULT_FILTERS);
  const [outerSkipped, setOuterSkipped] = useState(false);
  const [candidatePage, setCandidatePage] = useState(1);
  const [detailItemId, setDetailItemId] = useState<string | null>(null);
  const [modelSettings, setModelSettings] = useState<OutfitModelSettings>(DEFAULT_MODEL_SETTINGS);
  const [presets, setPresets] = useState<ModelPreset[]>([]);
  const [presetName, setPresetName] = useState("");
  const [modelDialogOpen, setModelDialogOpen] = useState(false);
  const [promptExpanded, setPromptExpanded] = useState(false);
  const [promptText, setPromptText] = useState("");
  const [promptEdited, setPromptEdited] = useState(false);
  const [composePreview, setComposePreview] = useState<ComposePreviewResponse | null>(null);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [recommendations, setRecommendations] = useState<RecommendationCard[]>([]);
  const [loadingRecommendations, setLoadingRecommendations] = useState(false);
  const [recommendationSource, setRecommendationSource] = useState<"api" | "fallback" | null>(null);
  const [recommendationError, setRecommendationError] = useState<string | null>(null);
  const [resultCandidates, setResultCandidates] = useState<OutfitGeneratedResultDto[]>([]);
  const [previewResultId, setPreviewResultId] = useState<string | null>(null);
  const [selectedResultId, setSelectedResultId] = useState<string | null>(null);
  const [excludedResultIds, setExcludedResultIds] = useState<string[]>([]);
  const [activeDraftId, setActiveDraftId] = useState<string | null>(null);
  const [lockedSummaryTags, setLockedSummaryTags] = useState<string[] | null>(null);
  const [saving, setSaving] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [statusText, setStatusText] = useState("상의와 하의를 먼저 선택해주세요.");

  async function refresh() {
    const [nextItems, nextOutfits] = await Promise.all([api.adminItems(), api.adminOutfits()]);
    setItems(nextItems);
    setOutfits(nextOutfits);
  }

  useEffect(() => {
    refresh().catch(() => null);
    setPresets(readStoredPresets());
    const lastModelSettings = readStoredModelSettings();
    if (lastModelSettings) {
      setModelSettings(lastModelSettings);
    }
  }, []);

  useEffect(() => {
    writeStoredModelSettings(modelSettings);
  }, [modelSettings]);

  const selectedItems = useMemo(
    () => ({
      top: items.find((item) => item.id === selectedIds.top) ?? null,
      bottom: items.find((item) => item.id === selectedIds.bottom) ?? null,
      outer: items.find((item) => item.id === selectedIds.outer) ?? null,
    }),
    [items, selectedIds],
  );

  const moodOptions = useMemo(() => collectTagOptions(items, "mood"), [items]);
  const tpoOptions = useMemo(() => collectTagOptions(items, "tpo"), [items]);
  const colorOptions = useMemo(() => collectColorOptions(items), [items]);
  const slotCandidateItems = useMemo(
    () =>
      items
        .filter((item) => item.category === filters.category)
        .filter((item) => item.isActive || selectedIds[item.category] === item.id)
        .sort(compareItems),
    [filters.category, items, selectedIds],
  );
  const strictCandidateItems = useMemo(
    () => slotCandidateItems.filter((item) => matchesNonCategoryFilters(item, filters)),
    [filters, slotCandidateItems],
  );
  const candidateItems = useMemo(
    () => (strictCandidateItems.length > 0 || !hasActiveFilterOverrides(filters) ? strictCandidateItems : slotCandidateItems),
    [filters, slotCandidateItems, strictCandidateItems],
  );
  const usingRelaxedCandidates = useMemo(
    () => candidateItems.length > 0 && strictCandidateItems.length === 0 && hasActiveFilterOverrides(filters),
    [candidateItems.length, filters, strictCandidateItems.length],
  );
  const derivedSummaryTags = useMemo(
    () => deriveSummaryTags(selectedItems, filters, moodOptions, tpoOptions),
    [filters, moodOptions, selectedItems, tpoOptions],
  );
  const visibleRecommendations = useMemo(() => recommendations.slice(0, 3), [recommendations]);
  const summaryTags = useMemo(
    () => normalizeLabels(lockedSummaryTags?.length ? lockedSummaryTags : derivedSummaryTags).slice(0, 5),
    [derivedSummaryTags, lockedSummaryTags],
  );
  const autoPrompt = useMemo(
    () => buildAutoPrompt(selectedItems, modelSettings, summaryTags),
    [modelSettings, selectedItems, summaryTags],
  );
  const modelSettingsSummary = useMemo(() => summarizeModelSettings(modelSettings), [modelSettings]);
  const activeResults = useMemo(
    (): Array<OutfitGeneratedResultDto & { status: "candidate" | "selected" | "excluded" }> =>
      resultCandidates.map((result) => ({
        ...result,
        status: selectedResultId === result.id ? "selected" : excludedResultIds.includes(result.id) ? "excluded" : "candidate",
      })),
    [excludedResultIds, resultCandidates, selectedResultId],
  );
  const previewResult = useMemo(
    () => activeResults.find((result) => result.id === previewResultId) ?? activeResults.find((result) => result.status !== "excluded") ?? null,
    [activeResults, previewResultId],
  );
  const selectedResult = useMemo(() => activeResults.find((result) => result.id === selectedResultId) ?? null, [activeResults, selectedResultId]);
  const totalCandidatePages = useMemo(() => Math.max(1, Math.ceil(candidateItems.length / ITEMS_PER_PAGE)), [candidateItems.length]);
  const pagedCandidateItems = useMemo(
    () => candidateItems.slice((candidatePage - 1) * ITEMS_PER_PAGE, candidatePage * ITEMS_PER_PAGE),
    [candidateItems, candidatePage],
  );
  const currentDetailItem = useMemo(() => items.find((item) => item.id === detailItemId) ?? null, [detailItemId, items]);
  const currentSlotLabel = useMemo(() => SLOT_LABELS[filters.category], [filters.category]);
  const candidatePages = useMemo(() => Array.from({ length: totalCandidatePages }, (_, index) => index + 1), [totalCandidatePages]);
  const saveReady = Boolean(selectedItems.top && selectedItems.bottom && title.trim());
  const hasGeneratedResults = resultCandidates.length > 0;
  const previewMode = useMemo<"compact" | "ready" | "generated">(
    () => (hasGeneratedResults ? "generated" : selectedItems.top && selectedItems.bottom ? "ready" : "compact"),
    [hasGeneratedResults, selectedItems.bottom, selectedItems.top],
  );
  const publishChecklist = useMemo(
    () => [
      { label: "상의 선택 완료", ready: Boolean(selectedItems.top) },
      { label: "하의 선택 완료", ready: Boolean(selectedItems.bottom) },
      { label: "코디 제목 입력 완료", ready: Boolean(title.trim()) },
      { label: "생성 결과 선택 완료", ready: Boolean(selectedResult) },
      { label: "태그 1개 이상", ready: summaryTags.length > 0 },
    ],
    [selectedItems.bottom, selectedItems.top, selectedResult, summaryTags.length, title],
  );
  const publishWarnings = useMemo(() => {
    const next: string[] = [];
    if (!selectedItems.outer && outerSkipped) next.push("아우터 없이 진행 중입니다.");
    const lowStock = SLOT_ORDER.map((role) => selectedItems[role]).filter(
      (item): item is ItemDto => Boolean(item && typeof item.stockCount === "number" && item.stockCount <= 1),
    );
    if (lowStock.length) next.push("재고가 적은 상품이 포함되어 있습니다.");
    if (summaryTags.length <= 1) next.push("태그가 적어 검색성이 낮을 수 있습니다.");
    return next;
  }, [outerSkipped, selectedItems, summaryTags.length]);
  const publishBlockers = useMemo(
    () => publishChecklist.filter((entry) => !entry.ready).map((entry) => `${entry.label} 상태를 확인해주세요.`),
    [publishChecklist],
  );
  const recentOutfits = useMemo(() => [...outfits].slice(-4).reverse(), [outfits]);
  const olderOutfits = useMemo(() => [...outfits].slice(0, Math.max(outfits.length - 4, 0)).reverse(), [outfits]);
  const currentPreviewUrl = previewResult
    ? assetUrl(previewResult.imageUrl ?? previewResult.imagePath)
    : composePreview
      ? assetUrl(composePreview.compositeImageUrl ?? composePreview.compositeImagePath)
      : null;

  useEffect(() => {
    if (!promptEdited) {
      setPromptText(autoPrompt);
    }
  }, [autoPrompt, promptEdited]);

  useEffect(() => {
    if (skipResultResetRef.current) {
      skipResultResetRef.current = false;
      return;
    }
    setResultCandidates([]);
    setSelectedResultId(null);
    setExcludedResultIds([]);
    setPreviewResultId(null);
  }, [selectedIds.bottom, selectedIds.outer, selectedIds.top, modelSettings]);

  useEffect(() => {
    setCandidatePage(1);
    setDetailItemId(null);
  }, [filters.category, filters.colorTone, filters.gender, filters.mood, filters.tpo]);

  useEffect(() => {
    if (candidatePage > totalCandidatePages) {
      setCandidatePage(totalCandidatePages);
    }
  }, [candidatePage, totalCandidatePages]);

  useEffect(() => {
    if (detailItemId && !candidateItems.some((item) => item.id === detailItemId)) {
      setDetailItemId(null);
    }
  }, [candidateItems, detailItemId]);

  useEffect(() => {
    if (!selectedItems.top || !selectedItems.bottom) {
      setComposePreview(null);
      setPreviewError(null);
      setLoadingPreview(false);
      return;
    }
    let cancelled = false;
    setLoadingPreview(true);
    setPreviewError(null);
    api
      .composePreview({
        topItemId: selectedItems.top.id,
        bottomItemId: selectedItems.bottom.id,
        outerItemId: selectedItems.outer?.id || undefined,
        modelSettings,
      })
      .then((payload) => {
        if (cancelled) return;
        setComposePreview(payload);
      })
      .catch((caught) => {
        if (cancelled) return;
        setPreviewError(caught instanceof Error ? caught.message : "코디 초안을 불러오지 못했습니다.");
      })
      .finally(() => {
        if (!cancelled) setLoadingPreview(false);
      });
    return () => {
      cancelled = true;
    };
  }, [modelSettings, selectedItems.bottom, selectedItems.outer, selectedItems.top]);

  useEffect(() => {
    let cancelled = false;
    setLoadingRecommendations(true);
    setRecommendationError(null);
    const recommendationTargetRole: "bottom" | "outer" | undefined = filters.category === "top" ? undefined : filters.category;

    if (filters.category === "top") {
      setRecommendations(buildLocalRecommendations(items, "top", selectedItems, filters));
      setRecommendationSource("fallback");
      setLoadingRecommendations(false);
      return;
    }

    api
      .recommendationCandidates({
        topItemId: selectedIds.top || undefined,
        bottomItemId: selectedIds.bottom || undefined,
        outerItemId: selectedIds.outer || undefined,
        targetRole: recommendationTargetRole,
        gender: filters.gender === "all" ? undefined : [filters.gender],
        mood: filters.mood === "all" ? undefined : [filters.mood],
        tpo: filters.tpo === "all" ? undefined : [filters.tpo],
        colorTone: filters.colorTone === "all" ? undefined : [filters.colorTone],
        excludeItemIds: Object.values(selectedIds).filter(Boolean),
        limit: 5,
      })
      .then((payload) => {
        if (cancelled) return;
        setRecommendations(
          payload.candidates.map((candidate) => ({
            item: candidate.item,
            reasons: candidate.matchReasons.slice(0, 2),
            role: payload.targetRole,
          })),
        );
        setRecommendationSource("api");
      })
      .catch((caught) => {
        if (cancelled) return;
        setRecommendations(buildLocalRecommendations(items, filters.category, selectedItems, filters));
        setRecommendationSource("fallback");
        setRecommendationError(caught instanceof Error ? caught.message : "추천 후보를 불러오지 못했습니다.");
      })
      .finally(() => {
        if (!cancelled) setLoadingRecommendations(false);
      });

    return () => {
      cancelled = true;
    };
  }, [filters, items, selectedIds, selectedItems]);

  function updateFilter<K extends keyof Filters>(key: K, value: Filters[K]) {
    setLockedSummaryTags(null);
    setFilters((current) => ({ ...current, [key]: value }));
  }

  function clearFilters() {
    setLockedSummaryTags(null);
    setFilters((current) => ({ ...DEFAULT_FILTERS, category: current.category }));
  }

  function selectItem(item: ItemDto) {
    setLockedSummaryTags(null);
    setStatusText(`${SLOT_LABELS[item.category]}를 적용했습니다.`);
    setSelectedIds((current) => ({ ...current, [item.category]: item.id }));
    if (item.category === "outer") {
      setOuterSkipped(false);
      return;
    }
    if (item.category === "top") {
      setOuterSkipped(false);
      setFilters((current) => ({ ...current, category: "bottom" }));
      return;
    }
    setFilters((current) => ({ ...current, category: "outer" }));
  }

  function skipOuter() {
    setLockedSummaryTags(null);
    setOuterSkipped(true);
    setSelectedIds((current) => ({ ...current, outer: "" }));
    setStatusText("아우터 없이 진행합니다.");
  }

  function browseSlot(role: SlotRole) {
    setFilters((current) => ({ ...current, category: role }));
    setActiveTab("builder");
  }

  function restorePrompt() {
    setPromptEdited(false);
    setPromptText(autoPrompt);
  }

  function applyPreset(preset: ModelPreset) {
    setModelSettings(preset.settings);
    setPresetName(preset.name);
    setStatusText(`'${preset.name}' preset을 적용했습니다.`);
  }

  function savePreset() {
    const nextName = presetName.trim();
    if (!nextName) return;
    const nextPreset: ModelPreset = { id: createLocalId(), name: nextName, settings: modelSettings };
    const existingIndex = presets.findIndex((preset) => normalizeText(preset.name) === normalizeText(nextName));
    const nextPresets =
      existingIndex >= 0
        ? presets.map((preset, index) => (index === existingIndex ? { ...nextPreset, id: presets[existingIndex].id } : preset))
        : [nextPreset, ...presets].slice(0, 8);
    setPresets(nextPresets);
    writeStoredPresets(nextPresets);
    setStatusText(`'${nextName}' preset을 저장했습니다.`);
  }

  async function generateResults() {
    if (!selectedItems.top || !selectedItems.bottom) return;
    setGenerating(true);
      setStatusText("AI 결과 후보를 생성하고 있습니다.");
    try {
      const payload = await api.generateOutfitResults({
        topItemId: selectedItems.top.id,
        bottomItemId: selectedItems.bottom.id,
        outerItemId: selectedItems.outer?.id || undefined,
        modelSettings,
        promptText: promptText.trim() || autoPrompt,
        summaryTags,
        variantCount: 4,
      });
      setComposePreview({
        compositeImagePath: payload.compositeImagePath,
        compositeImageUrl: payload.compositeImageUrl,
        poseLabel: summarizePose(modelSettings.pose),
      });
      setPromptText(payload.promptText);
      setPromptEdited(Boolean(promptText.trim() && promptText.trim() !== autoPrompt));
      setResultCandidates(payload.results);
      setSelectedResultId(null);
      setExcludedResultIds([]);
      setPreviewResultId(payload.results[0]?.id ?? null);
      setStatusText("생성 결과 후보를 확인하고 게시할 이미지를 선택해주세요.");
    } finally {
      setGenerating(false);
    }
  }

  async function upsertDraft() {
    if (!selectedItems.top || !selectedItems.bottom || !title.trim()) return null;
    const metadata: OutfitWorkbenchMetadata = {
      builderVersion: 5,
      workbenchMode: "ai",
      modelSettings,
      modelSettingsSummary,
      promptText: promptText.trim() || autoPrompt,
      selectedResultId,
      generatedResults: activeResults.map((result) => ({
        id: result.id,
        imagePath: result.imagePath,
        status: result.status,
      })),
      compositeImagePath: composePreview?.compositeImagePath ?? null,
      outerState: selectedItems.outer ? "selected" : outerSkipped ? "skipped" : "none",
    };
    const payload = {
      title: title.trim(),
      topItemId: selectedItems.top.id,
      bottomItemId: selectedItems.bottom.id,
      outerItemId: selectedItems.outer?.id || undefined,
      heroImagePath: composePreview?.compositeImagePath ?? null,
      summaryTags,
      priorityRank: activeDraftId
        ? outfits.find((outfit) => outfit.id === activeDraftId)?.priorityRank ?? outfits.length + 1
        : outfits.length + 1,
      metadata: metadata as Record<string, unknown>,
    };
    if (activeDraftId) {
      return api.patchOutfit(activeDraftId, payload);
    }
    return api.createOutfit(payload);
  }

  async function saveDraft() {
    if (!saveReady) return;
    setSaving(true);
    try {
      const saved = await upsertDraft();
      if (!saved) return;
      setActiveDraftId(saved.id);
      await refresh();
      setStatusText("현재 작업을 임시 저장했습니다.");
    } finally {
      setSaving(false);
    }
  }

  async function publishSelected() {
    if (!selectedResult || publishBlockers.length) return;
    setPublishing(true);
    try {
      const saved = await upsertDraft();
      if (!saved) return;
      setActiveDraftId(saved.id);
      await api.publishOutfit(saved.id);
      await refresh();
      setStatusText("선택한 결과를 게시했습니다.");
      setActiveTab("library");
    } finally {
      setPublishing(false);
    }
  }

  function previewResultCandidate(resultId: string) {
    if (excludedResultIds.includes(resultId)) return;
    setPreviewResultId(resultId);
  }

  function chooseResult(resultId: string) {
    setSelectedResultId(resultId);
    setExcludedResultIds((current) => current.filter((entry) => entry !== resultId));
    setPreviewResultId(resultId);
    setStatusText("게시할 결과를 선택했습니다.");
  }

  function excludeResult(resultId: string) {
    setExcludedResultIds((current) => (current.includes(resultId) ? current : [...current, resultId]));
    if (selectedResultId === resultId) {
      setSelectedResultId(null);
    }
    if (previewResultId === resultId) {
      const nextPreview = activeResults.find((result) => result.id !== resultId && result.status !== "excluded");
      setPreviewResultId(nextPreview?.id ?? null);
    }
  }

  function reuseOutfit(outfit: OutfitListItemDto) {
    const metadata = outfit.metadata as OutfitWorkbenchMetadata;
    const nextSelection = {
      top: getOutfitItemId(outfit, "top") ?? "",
      bottom: getOutfitItemId(outfit, "bottom") ?? "",
      outer: getOutfitItemId(outfit, "outer") ?? "",
    };
    const nextModelSettings = extractModelSettings(metadata);
    const nextResults = normalizeResultCandidates(outfit.generatedResults);
    const nextSelectedResultId = extractSelectedResultId(outfit, metadata);
    skipResultResetRef.current = true;
    setActiveTab("builder");
    setActiveDraftId(null);
    setSelectedIds(nextSelection);
    setTitle(outfit.title);
    setOuterSkipped(!nextSelection.outer);
    setLockedSummaryTags(outfit.summaryTags);
    setFilters({ ...DEFAULT_FILTERS, category: "top" });
    setCandidatePage(1);
    setDetailItemId(null);
    setModelSettings(nextModelSettings);
    setPromptText(
      typeof metadata.promptText === "string" && metadata.promptText.trim()
        ? metadata.promptText.trim()
        : buildAutoPrompt(
            {
              top: items.find((item) => item.id === nextSelection.top) ?? null,
              bottom: items.find((item) => item.id === nextSelection.bottom) ?? null,
              outer: items.find((item) => item.id === nextSelection.outer) ?? null,
            },
            nextModelSettings,
            outfit.summaryTags,
          ),
    );
    setPromptEdited(Boolean(typeof metadata.promptText === "string" && metadata.promptText.trim()));
    setComposePreview(
      outfit.heroImagePath
        ? {
            compositeImagePath: outfit.heroImagePath,
            compositeImageUrl: outfit.heroImageUrl ?? outfit.heroImagePath,
            poseLabel: summarizePose(nextModelSettings.pose),
          }
        : null,
    );
    setResultCandidates(nextResults);
    setSelectedResultId(nextSelectedResultId);
    setExcludedResultIds(nextResults.filter((result) => result.status === "excluded").map((result) => result.id));
    setPreviewResultId(nextSelectedResultId ?? nextResults.find((result) => result.status !== "excluded")?.id ?? null);
    setStatusText("보관함의 코디를 현재 워크벤치로 다시 불러왔습니다.");
  }

  return (
    <AdminShell title="코디 이미지 생성" layout="workbench">
      <div className="outfit-workbench outfit-workbench--full">
        <div className="builder-tabbar" role="tablist" aria-label="코디 작업 탭">
          <button type="button" role="tab" data-testid="builder-tab" aria-selected={activeTab === "builder"} className={`builder-tab${activeTab === "builder" ? " is-active" : ""}`} onClick={() => setActiveTab("builder")}>
            코디 생성
          </button>
          <button type="button" role="tab" data-testid="library-tab" aria-selected={activeTab === "library"} className={`builder-tab${activeTab === "library" ? " is-active" : ""}`} onClick={() => setActiveTab("library")}>
            보관함
          </button>
        </div>

        {activeTab === "builder" ? (
          <div className="builder-tab-panel workbench-builder-panel" data-testid="builder-panel">
            <Card>
              <div className="workbench-topbar">
                <div className="workbench-topbar__title">
                  <div className="workbench-title-field">
                    <span className="helper-text">코디 제목</span>
                    <input aria-label="outfit-title" value={title} onChange={(event) => setTitle(event.target.value)} placeholder="게시할 코디 제목" />
                  </div>
                  <span className="builder-inline-note">{statusText}</span>
                </div>
                <div className="workbench-topbar__summary">
                  <div className="outfit-summary-card" data-testid="model-settings-summary">
                    <div className="stack-tight">
                      <span className="helper-text">현재 모델 설정</span>
                      <strong>{modelSettingsSummary}</strong>
                    </div>
                    <GhostButton onClick={() => setModelDialogOpen(true)}>모델 설정 변경</GhostButton>
                  </div>
                  <div className="outfit-summary-card">
                    <div className="stack-tight">
                      <span className="helper-text">프롬프트</span>
                      <strong>{truncateText(promptText || autoPrompt || "추천 프롬프트를 준비하고 있습니다.", 64)}</strong>
                    </div>
                    <GhostButton onClick={() => setPromptExpanded((current) => !current)}>{promptExpanded ? "프롬프트 닫기" : "프롬프트 수정"}</GhostButton>
                  </div>
                </div>
                <div className="workbench-topbar__actions">
                  <div className="inline-actions">
                    <StatusBadge label={hasGeneratedResults ? "생성 결과 준비 완료" : loadingPreview ? "코디 초안 준비 중" : "코디 입력 대기"} tone={hasGeneratedResults || composePreview ? "success" : "neutral"} />
                    {previewError ? <StatusBadge label="초안 확인 필요" tone="warning" /> : null}
                  </div>
                  <div className="inline-actions workbench-topbar__actions-row">
                    {!hasGeneratedResults ? (
                      <>
                        <PrimaryButton data-testid="generate-results-button" disabled={!selectedItems.top || !selectedItems.bottom || generating} onClick={() => void generateResults()}>
                          {generating ? "이미지 생성 중..." : "이미지 생성하기"}
                        </PrimaryButton>
                        <SecondaryButton data-testid="save-draft-button" disabled={!saveReady || saving} onClick={() => void saveDraft()}>
                          {saving ? "임시 저장 중..." : "임시 저장"}
                        </SecondaryButton>
                      </>
                    ) : (
                      <>
                        <PrimaryButton data-testid="publish-selected-button" disabled={!selectedResult || publishBlockers.length > 0 || publishing} onClick={() => void publishSelected()}>
                          {publishing ? "게시 중..." : "선택한 결과 게시"}
                        </PrimaryButton>
                        <SecondaryButton data-testid="regenerate-results-button" disabled={!selectedItems.top || !selectedItems.bottom || generating} onClick={() => void generateResults()}>
                          {generating ? "다시 생성 중..." : "다시 생성"}
                        </SecondaryButton>
                        <GhostButton disabled={!saveReady || saving} onClick={() => void saveDraft()}>
                          {saving ? "임시 저장 중..." : "임시 저장"}
                        </GhostButton>
                      </>
                    )}
                  </div>
                </div>
              </div>

              <div className="workbench-slot-strip" data-testid="slot-strip">
                {SLOT_ORDER.map((role) => (
                  <SlotSummaryCard key={role} role={role} item={selectedItems[role]} skipped={role === "outer" && outerSkipped && !selectedItems.outer} active={filters.category === role} onChange={() => browseSlot(role)} onSkip={role === "outer" ? () => skipOuter() : undefined} />
                ))}
              </div>

              {promptExpanded ? (
                <div className="prompt-panel" data-testid="prompt-panel">
                  <div className="stack-tight">
                    <span className="helper-text">자동 생성된 프롬프트</span>
                    <textarea aria-label="prompt-textarea" value={promptText} rows={4} onChange={(event) => {
                      setPromptEdited(true);
                      setPromptText(event.target.value);
                    }} />
                  </div>
                  <div className="inline-actions">
                    <GhostButton onClick={restorePrompt}>추천 문구로 되돌리기</GhostButton>
                  </div>
                </div>
              ) : null}
            </Card>

            <div className={`workbench-layout${hasGeneratedResults ? " is-generated" : " is-prebuild"}`}>
              <div className="workbench-browser-column">
                <Card title={`${currentSlotLabel} 선택`} eyebrow="상품 브라우저">
                  <div className="workbench-browser">
                    <div className="builder-filter-toolbar builder-filter-toolbar--dense">
                      <SelectField label="카테고리" ariaLabel="filter-category" value={filters.category} onChange={(value) => updateFilter("category", value as SlotRole)}>
                        {SLOT_ORDER.map((role) => <option key={role} value={role}>{SLOT_LABELS[role]}</option>)}
                      </SelectField>
                      <SelectField label="성별" ariaLabel="filter-gender" value={filters.gender} onChange={(value) => updateFilter("gender", value as Filters["gender"])}>
                        <option value="all">전체</option>
                        <option value="female">여성</option>
                        <option value="male">남성</option>
                        <option value="unisex">유니섹스</option>
                      </SelectField>
                      <SelectField label="무드" ariaLabel="filter-mood" value={filters.mood} onChange={(value) => updateFilter("mood", value)}>
                        <option value="all">전체</option>
                        {moodOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                      </SelectField>
                      <SelectField label="상황" ariaLabel="filter-tpo" value={filters.tpo} onChange={(value) => updateFilter("tpo", value)}>
                        <option value="all">전체</option>
                        {tpoOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                      </SelectField>
                      <SelectField label="색감" ariaLabel="filter-color-tone" value={filters.colorTone} onChange={(value) => updateFilter("colorTone", value)}>
                        <option value="all">전체</option>
                        {colorOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                      </SelectField>
                      <GhostButton onClick={clearFilters}>필터 초기화</GhostButton>
                    </div>

                    <div className="workbench-browser__meta">
                      <strong data-testid="candidate-count">{currentSlotLabel} 후보 {candidateItems.length}개</strong>
                      <span className="builder-inline-note" data-testid={usingRelaxedCandidates ? "candidate-fallback-note" : undefined}>
                        {usingRelaxedCandidates
                          ? "현재 필터와 맞는 상품이 없어 기본 후보를 먼저 보여주고 있습니다."
                          : "첫 행에서 바로 고르고 초안을 확인할 수 있습니다."}
                      </span>
                    </div>

                    <div className="builder-recommendation-strip builder-recommendation-strip--inline" data-testid="recommendation-panel">
                      <div className="builder-recommendation-strip__header">
                        <div className="stack-tight">
                          <span className="helper-text">추천 후보</span>
                          <strong>현재 슬롯에 어울리는 후보</strong>
                        </div>
                        <div className="inline-actions">
                          <StatusBadge label={loadingRecommendations ? "불러오는 중" : recommendationSource === "fallback" ? "로컬 추천" : "추천 API"} tone={recommendationSource === "fallback" ? "warning" : "success"} />
                          {recommendationError ? <span className="builder-inline-note">{recommendationError}</span> : null}
                        </div>
                      </div>
                      <div className="builder-recommendation-strip__list builder-recommendation-strip__list--inline">
                        {visibleRecommendations.map((candidate) => <RecommendationCardView key={`${candidate.role}-${candidate.item.id}`} candidate={candidate} onApply={() => selectItem(candidate.item)} />)}
                        {!visibleRecommendations.length && !loadingRecommendations ? <span className="builder-inline-note">현재 조건과 맞는 추천 후보가 아직 없습니다.</span> : null}
                      </div>
                    </div>

                    <div className="builder-card-grid builder-card-grid--paged" data-testid="candidate-grid">
                      {pagedCandidateItems.map((item) => <CandidateCardView key={item.id} item={item} selected={selectedIds[item.category] === item.id} detailOpen={detailItemId === item.id} onSelect={() => selectItem(item)} onToggleDetails={() => setDetailItemId((current) => current === item.id ? null : item.id)} />)}
                    </div>
                    {!candidateItems.length ? <p className="builder-empty-note">현재 선택 가능한 상품이 없습니다.</p> : null}

                    {candidateItems.length ? (
                      <div className="candidate-pagination" data-testid="candidate-pagination">
                        <GhostButton disabled={candidatePage === 1} onClick={() => setCandidatePage((current) => Math.max(1, current - 1))}>이전</GhostButton>
                        <div className="candidate-pagination__pages">
                          {candidatePages.map((pageNumber) => <button key={pageNumber} type="button" data-testid={`candidate-page-${pageNumber}`} className={`candidate-pagination__page${candidatePage === pageNumber ? " is-active" : ""}`} onClick={() => setCandidatePage(pageNumber)}>{pageNumber}</button>)}
                        </div>
                        <GhostButton disabled={candidatePage === totalCandidatePages} onClick={() => setCandidatePage((current) => Math.min(totalCandidatePages, current + 1))}>다음</GhostButton>
                      </div>
                    ) : null}

                    {currentDetailItem ? <CandidateDetailTray item={currentDetailItem} onClose={() => setDetailItemId(null)} /> : null}
                  </div>
                </Card>
              </div>

              <div className="workbench-rail">
                <Card title={hasGeneratedResults ? "생성된 코디 이미지" : "코디 초안"} eyebrow={hasGeneratedResults ? "생성 결과" : "생성 전 입력 확인"}>
                  <div className={`builder-preview-panel builder-preview-panel--${previewMode}`} data-testid="preview-panel" data-preview-mode={previewMode}>
                    <div className={`ai-stage ai-stage--${previewMode}`} data-testid={hasGeneratedResults ? "generated-stage" : "composite-stage"}>
                      {currentPreviewUrl ? (
                        <img src={currentPreviewUrl} alt={hasGeneratedResults ? "생성된 코디 이미지" : "코디 초안"} className="ai-stage__image" data-testid={hasGeneratedResults ? "generated-preview-image" : "compose-preview-image"} />
                      ) : (
                        <div className="builder-preview-empty">
                          <strong>{previewMode === "compact" ? "상품을 고르면 초안이 생깁니다." : "코디 초안이 여기에 표시됩니다."}</strong>
                          <span className="builder-inline-note">{previewMode === "compact" ? "상의와 하의를 먼저 선택해주세요." : "입력값을 기준으로 초안을 준비하고 있습니다."}</span>
                        </div>
                      )}
                      <div className="ai-stage__meta">
                        <StatusBadge label={hasGeneratedResults ? (selectedResult ? "게시할 결과 선택 완료" : "결과 후보를 골라주세요") : loadingPreview ? "코디 초안 생성 중" : "입력 확인 단계"} tone={selectedResult || composePreview ? "success" : "warning"} />
                        {composePreview?.poseLabel ? <TagChip label={composePreview.poseLabel} /> : null}
                      </div>
                    </div>

                    {hasGeneratedResults && composePreview ? (
                      <div className="builder-draft-reference">
                        <div className="stack-tight">
                          <span className="helper-text">코디 초안</span>
                          <span className="builder-inline-note">AI 결과와 별도로 저장되는 입력 확인용 썸네일입니다.</span>
                        </div>
                        <img src={assetUrl(composePreview.compositeImageUrl ?? composePreview.compositeImagePath)} alt="코디 초안 썸네일" />
                      </div>
                    ) : null}

                    <div className="builder-preview-tags">
                      <span className="helper-text">요약 태그</span>
                      <div className="chip-row">
                        {summaryTags.map((tag) => <TagChip key={tag} label={tag} />)}
                        {!summaryTags.length ? <TagChip label="태그 없음" /> : null}
                      </div>
                    </div>
                    {previewError ? <p className="builder-inline-note">{previewError}</p> : null}
                  </div>
                </Card>

                {hasGeneratedResults ? (
                  <Card title="결과 선택 및 게시" eyebrow="생성 결과 / 게시 전 확인">
                    <div className="builder-summary-panel">
                      <div className="stack-tight">
                        <span className="helper-text">생성 결과 후보</span>
                        <div className="generated-results-grid" data-testid="generated-results-panel">
                          {activeResults.map((result) => <GeneratedResultCard key={result.id} result={result} previewing={previewResult?.id === result.id} onPreview={() => previewResultCandidate(result.id)} onSelect={() => chooseResult(result.id)} onExclude={() => excludeResult(result.id)} />)}
                        </div>
                      </div>

                      <div className="builder-checklist" data-testid="publish-checklist">
                        {publishChecklist.map((entry) => <ChecklistRow key={entry.label} label={entry.label} ready={entry.ready} />)}
                      </div>

                      {publishBlockers.length ? <AlertBox tone="danger" title="필수 확인" entries={publishBlockers} /> : null}
                      {publishWarnings.length ? <AlertBox tone="warning" title="권장 확인" entries={publishWarnings} /> : null}

                      <details className="builder-secondary-details">
                        <summary>보조 정보</summary>
                        <div className="stack-tight">
                          {SLOT_ORDER.map((role) => selectedItems[role] ? <span key={role} className="builder-inline-note">{SLOT_LABELS[role]} 상품번호 #{selectedItems[role]?.sourceItemId} / fit {selectedItems[role]?.fit} / {selectedItems[role]?.seasonBucket}</span> : null)}
                        </div>
                      </details>
                    </div>
                  </Card>
                ) : (
                  <Card title="게시 준비 상태" eyebrow="생성 전 간단 확인">
                    <div className="builder-summary-panel builder-summary-panel--compact">
                      <div className="builder-checklist" data-testid="publish-checklist">
                        {publishChecklist.map((entry) => <ChecklistRow key={entry.label} label={entry.label} ready={entry.ready} />)}
                      </div>
                      {publishWarnings.length ? <AlertBox tone="warning" title="권장 확인" entries={publishWarnings} /> : null}
                    </div>
                  </Card>
                )}
              </div>
            </div>

            {modelDialogOpen ? <ModelSettingsDialog modelSettings={modelSettings} presets={presets} presetName={presetName} onPresetNameChange={setPresetName} onChange={setModelSettings} onApplyPreset={applyPreset} onSavePreset={savePreset} onClose={() => setModelDialogOpen(false)} /> : null}
          </div>
        ) : (
          <div className="builder-tab-panel" data-testid="library-panel">
            <Card title="최근 생성 결과" eyebrow="다시 불러오기 / 게시 상태">
              <div className="stack">
                {recentOutfits.map((outfit) => <LibraryCard key={outfit.id} outfit={outfit} compact={false} onPublish={async () => {
                  await api.publishOutfit(outfit.id);
                  await refresh();
                }} onReuse={() => reuseOutfit(outfit)} />)}
                {!recentOutfits.length ? <p className="builder-empty-note">아직 저장된 코디가 없습니다.</p> : null}
              </div>
            </Card>

            <Card title="저장된 코디" eyebrow="전체 목록">
              <div className="stack">
                {olderOutfits.map((outfit) => <LibraryCard key={outfit.id} outfit={outfit} compact onPublish={async () => {
                  await api.publishOutfit(outfit.id);
                  await refresh();
                }} onReuse={() => reuseOutfit(outfit)} />)}
                {!olderOutfits.length && recentOutfits.length ? <p className="builder-empty-note">최근 생성 결과가 위에 모두 표시되고 있습니다.</p> : null}
              </div>
            </Card>
          </div>
        )}
      </div>
    </AdminShell>
  );
}

function SelectField({ label, ariaLabel, value, onChange, children }: { label: string; ariaLabel: string; value: string; onChange(value: string): void; children: React.ReactNode }) {
  return (
    <label className="builder-filter-field">
      <span className="helper-text">{label}</span>
      <select aria-label={ariaLabel} value={value} onChange={(event) => onChange(event.target.value)}>
        {children}
      </select>
    </label>
  );
}

function SlotSummaryCard({ role, item, skipped, active, onChange, onSkip }: { role: SlotRole; item: ItemDto | null; skipped: boolean; active: boolean; onChange(): void; onSkip?: () => void }) {
  const statusLabel = item ? "선택 완료" : skipped ? "선택 안 함" : "선택 전";
  return (
    <div className={`builder-slot-summary${item ? " is-selected" : ""}${skipped ? " is-skipped" : ""}${active ? " is-active" : ""}`} data-testid={`slot-${role}`}>
      <div className="builder-slot-summary__header">
        <TagChip label={SLOT_LABELS[role]} active={active} />
        <StatusBadge label={statusLabel} tone={item ? "success" : skipped ? "warning" : "neutral"} />
      </div>
      <div className="builder-slot-summary__body">
        {item ? <img alt={getOperatingName(item)} src={resolveItemImage(item)} className="builder-slot-summary__image" /> : <div className="builder-slot-summary__placeholder" />}
        <div className="stack-tight">
          <strong>{item ? getOperatingName(item) : skipped ? "선택 안 함" : SLOT_LABELS[role]}</strong>
          <span className="builder-inline-note">{item ? item.subCategory : role === "outer" ? "선택 안 해도 됩니다." : "먼저 골라주세요."}</span>
        </div>
      </div>
      <div className="builder-slot-summary__actions">
        <SecondaryButton onClick={onChange}>{item ? "변경" : "선택"}</SecondaryButton>
        {role === "outer" ? <GhostButton onClick={onSkip}>선택 안 함</GhostButton> : null}
      </div>
    </div>
  );
}

function CandidateCardView({ item, selected, detailOpen, onSelect, onToggleDetails }: { item: ItemDto; selected: boolean; detailOpen: boolean; onSelect(): void; onToggleDetails(): void }) {
  const tagLabels = [...getTagLabels(item, "mood"), ...getTagLabels(item, "tpo")].slice(0, 2);
  return (
    <div className={`builder-item-card builder-item-card--dense${selected ? " is-selected" : ""}`}>
      <button type="button" data-testid={`candidate-card-${item.id}`} onClick={onSelect} className="builder-item-card__select">
        <img alt={getOperatingName(item)} src={resolveItemImage(item)} className="builder-item-card__image" />
        <div className="stack-tight">
          <strong>{getOperatingName(item)}</strong>
          <span className="builder-inline-note">{SLOT_LABELS[item.category]} / {item.subCategory}</span>
          <div className="chip-row">
            <TagChip label={item.colorTone} />
            {tagLabels.map((tag) => <TagChip key={`${item.id}-${tag}`} label={tag} />)}
          </div>
          <span className="builder-inline-note">{[item.displayZone, item.displayRack].filter(Boolean).join(" / ") || "매장 위치 미등록"}</span>
        </div>
      </button>
      <div className="builder-item-card__footer">
        <div className="inline-actions">
          {renderStockWarning(item)}
          <span className="builder-item-card__source">상품번호 #{item.sourceItemId}</span>
        </div>
        <button type="button" className={`builder-item-card__details-toggle${detailOpen ? " is-active" : ""}`} onClick={onToggleDetails}>
          {detailOpen ? "상세 닫기" : "상세 정보 보기"}
        </button>
      </div>
    </div>
  );
}

function CandidateDetailTray({ item, onClose }: { item: ItemDto; onClose(): void }) {
  const tags = [...getTagLabels(item, "mood"), ...getTagLabels(item, "tpo")];
  return (
    <div className="candidate-detail-tray" data-testid="candidate-detail-tray">
      <div className="candidate-detail-tray__header">
        <div className="stack-tight">
          <span className="helper-text">상세 정보 보기</span>
          <strong>{getOperatingName(item)}</strong>
        </div>
        <GhostButton onClick={onClose}>닫기</GhostButton>
      </div>
      <div className="candidate-detail-tray__grid">
        <div className="stack-tight">
          <span className="helper-text">기본 정보</span>
          <span className="builder-inline-note">상품번호 #{item.sourceItemId}</span>
          <span className="builder-inline-note">fit {item.fit}</span>
          <span className="builder-inline-note">계절 {item.seasonBucket}</span>
          <span className="builder-inline-note">온도 {item.temperatureRange[0]}-{item.temperatureRange[1]}C</span>
        </div>
        <div className="stack-tight">
          <span className="helper-text">운영 정보</span>
          <span className="builder-inline-note">위치 {[item.displayZone, item.displayRack].filter(Boolean).join(" / ") || "미등록"}</span>
          <span className="builder-inline-note">재고 {typeof item.stockCount === "number" ? `${item.stockCount}개` : "미등록"}</span>
          <span className="builder-inline-note">노트 {item.displayNote || "없음"}</span>
        </div>
        <div className="stack-tight">
          <span className="helper-text">태그</span>
          <div className="chip-row">
            {tags.map((tag) => <TagChip key={`${item.id}-detail-${tag}`} label={tag} />)}
            {!tags.length ? <TagChip label="태그 없음" /> : null}
          </div>
        </div>
      </div>
      <pre className="candidate-detail-tray__metadata">{JSON.stringify(item.manualMetadata ?? {}, null, 2)}</pre>
    </div>
  );
}

function RecommendationCardView({ candidate, onApply }: { candidate: RecommendationCard; onApply(): void }) {
  return (
    <div className="builder-recommendation-card" data-testid={`recommendation-card-${candidate.item.id}`}>
      <img alt={getOperatingName(candidate.item)} src={resolveItemImage(candidate.item)} className="builder-recommendation-card__image" />
      <div className="stack-tight">
        <strong>{getOperatingName(candidate.item)}</strong>
        <div className="chip-row">
          {candidate.reasons.map((reason) => <TagChip key={`${candidate.item.id}-${reason}`} label={reason} />)}
        </div>
      </div>
      <PrimaryButton onClick={onApply}>적용</PrimaryButton>
    </div>
  );
}

function GeneratedResultCard({ result, previewing, onPreview, onSelect, onExclude }: { result: OutfitGeneratedResultDto & { status: "candidate" | "selected" | "excluded" }; previewing: boolean; onPreview(): void; onSelect(): void; onExclude(): void }) {
  const thumbnail = assetUrl(result.imageUrl ?? result.imagePath);
  return (
    <div className={`generated-result-card${previewing ? " is-previewing" : ""}${result.status === "excluded" ? " is-excluded" : ""}`} data-testid={`generated-result-${result.id}`}>
      {thumbnail ? <img src={thumbnail} alt={`생성 결과 ${result.id}`} onClick={onPreview} /> : <div className="generated-result-card__placeholder" />}
      <div className="inline-actions">
        <StatusBadge label={result.status === "selected" ? "게시 선택" : result.status === "excluded" ? "제외됨" : "후보"} tone={result.status === "selected" ? "success" : result.status === "excluded" ? "warning" : "neutral"} />
        {previewing ? <TagChip label="미리보기" active /> : null}
      </div>
      <div className="inline-actions">
        <SecondaryButton onClick={onSelect}>선택</SecondaryButton>
        <GhostButton onClick={onExclude}>제외</GhostButton>
      </div>
    </div>
  );
}

function LibraryCard({ outfit, compact, onPublish, onReuse }: { outfit: OutfitListItemDto; compact: boolean; onPublish(): Promise<void>; onReuse(): void }) {
  return (
    <div className={`builder-library-card${compact ? " is-compact" : ""}`}>
      <img alt={outfit.title} src={resolveOutfitImage(outfit)} className="builder-library-card__image" />
      <div className="stack-tight">
        <strong>{outfit.title}</strong>
        <div className="chip-row">
          <TagChip label={outfit.status === "published" ? "게시됨" : "임시 저장"} />
          {outfit.summaryTags.slice(0, compact ? 2 : 4).map((tag) => <TagChip key={`${outfit.id}-${tag}`} label={tag} />)}
        </div>
        <span className="builder-inline-note">{outfit.selectedResultImageUrl ? "AI 결과 이미지 기준" : "코디 초안 썸네일 fallback"}</span>
      </div>
      <div className="inline-actions">
        <StatusBadge label={outfit.status === "published" ? "게시" : outfit.status === "archived" ? "보관" : "임시 저장"} tone={outfit.status === "published" ? "success" : outfit.status === "archived" ? "warning" : "neutral"} />
        <GhostButton data-testid={`reuse-outfit-${outfit.id}`} onClick={onReuse}>다시 불러오기</GhostButton>
        {outfit.status !== "published" ? <PrimaryButton data-testid={`publish-outfit-${outfit.id}`} onClick={() => {
          void onPublish();
        }}>게시</PrimaryButton> : null}
      </div>
    </div>
  );
}

function ModelSettingsDialog({ modelSettings, presets, presetName, onPresetNameChange, onChange, onApplyPreset, onSavePreset, onClose }: { modelSettings: OutfitModelSettings; presets: ModelPreset[]; presetName: string; onPresetNameChange(value: string): void; onChange(value: OutfitModelSettings): void; onApplyPreset(preset: ModelPreset): void; onSavePreset(): void; onClose(): void }) {
  function update<K extends keyof OutfitModelSettings>(key: K, value: OutfitModelSettings[K]) {
    onChange({ ...modelSettings, [key]: value });
  }

  return (
    <div className="dialog-backdrop" role="presentation">
      <div className="dialog-surface" role="dialog" aria-modal="true" data-testid="model-settings-dialog">
        <div className="dialog-header">
          <div className="stack-tight">
            <span className="helper-text">모델 설정</span>
            <strong>{summarizeModelSettings(modelSettings)}</strong>
          </div>
          <GhostButton onClick={onClose}>닫기</GhostButton>
        </div>
        <div className="field-grid">
          <SelectField label="모델 성별" ariaLabel="model-gender" value={modelSettings.gender} onChange={(value) => update("gender", value as OutfitModelSettings["gender"])}>
            <option value="female">여성</option>
            <option value="male">남성</option>
            <option value="unisex">유니섹스</option>
          </SelectField>
          <SelectField label="포즈" ariaLabel="model-pose" value={modelSettings.pose} onChange={(value) => update("pose", value as OutfitModelSettings["pose"])}>
            <option value="front">정면</option>
            <option value="three-quarter">사선</option>
            <option value="walking">워킹</option>
            <option value="sitting">착석</option>
          </SelectField>
          <SelectField label="배경" ariaLabel="model-background" value={modelSettings.background} onChange={(value) => update("background", value as OutfitModelSettings["background"])}>
            <option value="studio">기본</option>
            <option value="store">매장</option>
            <option value="outdoor">야외</option>
          </SelectField>
          <SelectField label="스타일 톤" ariaLabel="model-style-tone" value={modelSettings.styleTone} onChange={(value) => update("styleTone", value as OutfitModelSettings["styleTone"])}>
            <option value="basic">기본 톤</option>
            <option value="editorial">에디토리얼</option>
            <option value="soft">소프트</option>
            <option value="street">스트리트</option>
          </SelectField>
        </div>
        <div className="stack-tight">
          <span className="helper-text">preset</span>
          <div className="chip-row">
            {presets.map((preset) => <button key={preset.id} type="button" className="ll-button ll-button--secondary" onClick={() => onApplyPreset(preset)}>{preset.name}</button>)}
            {!presets.length ? <span className="builder-inline-note">최근 저장한 preset이 없습니다.</span> : null}
          </div>
        </div>
        <div className="dialog-footer">
          <input aria-label="preset-name" value={presetName} onChange={(event) => onPresetNameChange(event.target.value)} placeholder="preset 이름" />
          <PrimaryButton onClick={onSavePreset}>preset 저장 / 수정</PrimaryButton>
        </div>
      </div>
    </div>
  );
}

function ChecklistRow({ label, ready }: { label: string; ready: boolean }) {
  return (
    <div className={`builder-checklist__row${ready ? " is-ready" : ""}`}>
      <span>{label}</span>
      <StatusBadge label={ready ? "완료" : "필요"} tone={ready ? "success" : "danger"} />
    </div>
  );
}

function AlertBox({ tone, title, entries }: { tone: "danger" | "warning"; title: string; entries: string[] }) {
  return (
    <div className={`builder-alert builder-alert--${tone}`}>
      <strong>{title}</strong>
      <ul className="builder-alert__list">
        {entries.map((entry) => <li key={entry}>{entry}</li>)}
      </ul>
    </div>
  );
}

function renderStockWarning(item: ItemDto) {
  if (typeof item.stockCount !== "number" || item.stockCount > 1) return null;
  return <StatusBadge label={item.stockCount <= 0 ? "품절" : "재고 1개"} tone={item.stockCount <= 0 ? "danger" : "warning"} />;
}

function resolveItemImage(item: ItemDto) {
  return assetUrl(item.localImageUrl ?? item.imageUrl ?? item.sourceImageUrl);
}

function resolveOutfitImage(outfit: OutfitListItemDto) {
  return assetUrl(outfit.selectedResultImageUrl ?? outfit.selectedResultImagePath ?? outfit.heroImageUrl ?? outfit.heroImagePath);
}

function getOutfitItemId(outfit: OutfitListItemDto, role: SlotRole) {
  return outfit.items.find((entry) => entry.role === role)?.item.id ?? null;
}

function getOperatingName(item: ItemDto | null) {
  if (!item) return "";
  const direct = item.operatingName?.trim();
  if (direct) return direct;
  const metadata = item.manualMetadata ?? {};
  const viaMetadata =
    typeof metadata.operatingName === "string"
      ? metadata.operatingName.trim()
      : typeof metadata.operating_name === "string"
        ? metadata.operating_name.trim()
        : "";
  return viaMetadata || item.subCategory;
}

function deriveSummaryTags(selectedItems: Record<SlotRole, ItemDto | null>, filters: Filters, moodOptions: Array<{ value: string; label: string }>, tpoOptions: Array<{ value: string; label: string }>) {
  const values = new Set<string>();
  for (const role of SLOT_ORDER) {
    for (const label of [...getTagLabels(selectedItems[role], "mood"), ...getTagLabels(selectedItems[role], "tpo")].slice(0, 2)) {
      values.add(label);
    }
  }
  if (filters.mood !== "all") values.add(moodOptions.find((option) => option.value === filters.mood)?.label ?? filters.mood);
  if (filters.tpo !== "all") values.add(tpoOptions.find((option) => option.value === filters.tpo)?.label ?? filters.tpo);
  if (filters.colorTone !== "all") values.add(filters.colorTone);
  return Array.from(values).slice(0, 5);
}

function buildLocalRecommendations(items: ItemDto[], role: SlotRole, selectedItems: Record<SlotRole, ItemDto | null>, filters: Filters) {
  const anchors = SLOT_ORDER.map((slot) => selectedItems[slot]).filter((item): item is ItemDto => item !== null);
  const selectedItemIds = new Set(anchors.map((item) => item.id));
  const anchorTags = new Set(anchors.flatMap((item) => [...getTagSlugs(item, "mood"), ...getTagSlugs(item, "tpo")]));
  return items
    .filter((item) => matchesFilters(item, { ...filters, category: role }))
    .filter((item) => item.isActive && !selectedItemIds.has(item.id))
    .map((item) => {
      const reasons: string[] = [];
      const sharedTags = [...new Set([...getTagSlugs(item, "mood"), ...getTagSlugs(item, "tpo")])].filter((tag) => anchorTags.has(tag));
      if (sharedTags.length) reasons.push(`${sharedTags[0]} 연결`);
      if (item.availabilityStatus === "low") reasons.push("재고 적음");
      if (!reasons.length) reasons.push("현재 슬롯 적합");
      return { item, reasons: reasons.slice(0, 2), role };
    })
    .slice(0, 5);
}

function matchesFilters(item: ItemDto, filters: Filters) {
  if (item.category !== filters.category) return false;
  return matchesNonCategoryFilters(item, filters);
}

function matchesNonCategoryFilters(item: ItemDto, filters: Filters) {
  if (filters.gender !== "all") {
    const itemGender = normalizeText(item.gender);
    const filterGender = normalizeText(filters.gender);
    if (itemGender !== filterGender && itemGender !== "unisex") return false;
  }
  if (filters.mood !== "all" && !matchesTag(item, "mood", filters.mood)) return false;
  if (filters.tpo !== "all" && !matchesTag(item, "tpo", filters.tpo)) return false;
  if (filters.colorTone !== "all" && normalizeText(item.colorTone) !== normalizeText(filters.colorTone)) return false;
  return true;
}

function hasActiveFilterOverrides(filters: Filters) {
  return filters.gender !== "all" || filters.mood !== "all" || filters.tpo !== "all" || filters.colorTone !== "all";
}

function compareItems(left: ItemDto, right: ItemDto) {
  const availabilityOrder = (item: ItemDto) => item.availabilityStatus === "available" ? 0 : item.availabilityStatus === "low" ? 1 : item.availabilityStatus === "out" ? 2 : 3;
  return availabilityOrder(left) - availabilityOrder(right) || getOperatingName(left).localeCompare(getOperatingName(right));
}

function collectTagOptions(items: ItemDto[], kind: "mood" | "tpo") {
  const values = new Map<string, string>();
  for (const item of items) {
    for (const tag of getTags(item, kind)) {
      const key = normalizeText(tag.slug ?? tag.label);
      if (key && !values.has(key)) values.set(key, tag.label);
    }
  }
  return Array.from(values, ([value, label]) => ({ value, label })).sort((left, right) => left.label.localeCompare(right.label));
}

function collectColorOptions(items: ItemDto[]) {
  const values = new Map<string, string>();
  for (const item of items) {
    const key = normalizeText(item.colorTone);
    if (key && !values.has(key)) values.set(key, item.colorTone);
  }
  return Array.from(values, ([value, label]) => ({ value, label })).sort((left, right) => left.label.localeCompare(right.label));
}

function matchesTag(item: ItemDto | null, kind: "mood" | "tpo", value: string) {
  const target = normalizeText(value);
  return getTags(item, kind).some((tag) => normalizeText(tag.slug ?? tag.label) === target || normalizeText(tag.label) === target);
}

function getTagLabels(item: ItemDto | null, kind: "mood" | "tpo") {
  return getTags(item, kind).map((tag) => tag.label);
}

function getTagSlugs(item: ItemDto | null, kind: "mood" | "tpo") {
  return getTags(item, kind).map((tag) => normalizeText(tag.slug ?? tag.label)).filter(Boolean);
}

function getTags(item: ItemDto | null, kind: "mood" | "tpo"): TagLike[] {
  if (!item) return [];
  const raw = item.tags as unknown;
  if (Array.isArray(raw)) {
    return raw.filter((tag): tag is TagLike => Boolean(tag && typeof tag === "object" && "label" in tag && (tag as TagLike).kind === kind));
  }
  if (raw && typeof raw === "object" && kind in raw) {
    const values = (raw as Record<string, unknown>)[kind];
    if (Array.isArray(values)) return values.filter((tag): tag is TagLike => Boolean(tag && typeof tag === "object" && "label" in tag));
  }
  return [];
}

function summarizeModelSettings(modelSettings: OutfitModelSettings) {
  return [modelSettings.gender === "female" ? "여성 모델" : modelSettings.gender === "male" ? "남성 모델" : "유니섹스 모델", summarizePose(modelSettings.pose), summarizeBackground(modelSettings.background), summarizeStyleTone(modelSettings.styleTone)].join(" / ");
}

function summarizePose(pose: OutfitModelSettings["pose"]) {
  return pose === "front" ? "정면 포즈" : pose === "three-quarter" ? "사선 포즈" : pose === "walking" ? "워킹 포즈" : "착석 포즈";
}

function summarizeBackground(background: OutfitModelSettings["background"]) {
  return background === "studio" ? "기본 배경" : background === "store" ? "매장 배경" : "야외 배경";
}

function summarizeStyleTone(styleTone: OutfitModelSettings["styleTone"]) {
  return styleTone === "basic" ? "기본 톤" : styleTone === "editorial" ? "에디토리얼 톤" : styleTone === "soft" ? "소프트 톤" : "스트리트 톤";
}

function buildAutoPrompt(selectedItems: Record<SlotRole, ItemDto | null>, modelSettings: OutfitModelSettings, summaryTags: string[]) {
  if (!selectedItems.top || !selectedItems.bottom) return "";
  const parts = [`${modelSettings.gender === "female" ? "여성" : modelSettings.gender === "male" ? "남성" : "유니섹스"} 모델`, `${getOperatingName(selectedItems.top)} 착용`, `${getOperatingName(selectedItems.bottom)} 매치`];
  if (selectedItems.outer) parts.push(`${getOperatingName(selectedItems.outer)} 레이어드`);
  parts.push(summarizePose(modelSettings.pose));
  parts.push(summarizeBackground(modelSettings.background));
  parts.push(summarizeStyleTone(modelSettings.styleTone));
  if (summaryTags.length) parts.push(`무드 ${summaryTags.slice(0, 3).join(", ")}`);
  return parts.join(", ");
}

function normalizeLabels(values: string[] | null | undefined) {
  const next: string[] = [];
  const seen = new Set<string>();
  for (const value of values ?? []) {
    const normalized = value.trim();
    if (!normalized || seen.has(normalizeText(normalized))) continue;
    seen.add(normalizeText(normalized));
    next.push(normalized);
  }
  return next;
}

function normalizeText(value: string | null | undefined) {
  return (value ?? "").trim().toLowerCase();
}

function truncateText(value: string, length: number) {
  if (value.length <= length) return value;
  return `${value.slice(0, length - 3)}...`;
}

function createLocalId() {
  return `preset-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`;
}

function readStoredModelSettings() {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(MODEL_SETTINGS_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<OutfitModelSettings>;
    return extractModelSettings({ modelSettings: parsed });
  } catch {
    return null;
  }
}

function writeStoredModelSettings(modelSettings: OutfitModelSettings) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(MODEL_SETTINGS_KEY, JSON.stringify(modelSettings));
}

function readStoredPresets() {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(MODEL_PRESETS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as Array<{ id: string; name: string; settings: Partial<OutfitModelSettings> }>;
    return parsed.filter((entry) => entry && typeof entry.id === "string" && typeof entry.name === "string").map((entry) => ({ id: entry.id, name: entry.name, settings: extractModelSettings({ modelSettings: entry.settings }) }));
  } catch {
    return [];
  }
}

function writeStoredPresets(presets: ModelPreset[]) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(MODEL_PRESETS_KEY, JSON.stringify(presets));
}

function extractModelSettings(metadata: OutfitWorkbenchMetadata | null | undefined): OutfitModelSettings {
  const source = metadata?.modelSettings ?? {};
  return {
    gender: source.gender === "male" || source.gender === "unisex" ? source.gender : "female",
    pose: source.pose === "three-quarter" || source.pose === "walking" || source.pose === "sitting" ? source.pose : "front",
    background: source.background === "store" || source.background === "outdoor" ? source.background : "studio",
    styleTone: source.styleTone === "editorial" || source.styleTone === "soft" || source.styleTone === "street" ? source.styleTone : "basic",
  };
}

function normalizeResultCandidates(results: OutfitListItemDto["generatedResults"]) {
  return (results ?? []).map((result) => ({ id: result.id, imagePath: result.imagePath, imageUrl: result.imageUrl, status: result.status }));
}

function extractSelectedResultId(outfit: OutfitListItemDto, metadata: OutfitWorkbenchMetadata) {
  if (typeof metadata.selectedResultId === "string" && metadata.selectedResultId.trim()) {
    return metadata.selectedResultId.trim();
  }
  return outfit.generatedResults.find((result) => result.status === "selected")?.id ?? null;
}
