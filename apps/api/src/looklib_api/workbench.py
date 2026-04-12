from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Mapping, Sequence

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from looklib_db.config import get_settings
from looklib_db.models import Item


DEFAULT_MODEL_SETTINGS = {
    "gender": "female",
    "pose": "front",
    "background": "studio",
    "styleTone": "basic",
}

POSE_LABELS = {
    "front": "정면 포즈",
    "three-quarter": "사선 포즈",
    "walking": "워킹 포즈",
    "sitting": "착석 포즈",
}

BACKGROUND_LABELS = {
    "studio": "기본 배경",
    "store": "매장 배경",
    "outdoor": "외부 배경",
}

STYLE_TONE_LABELS = {
    "basic": "기본 톤",
    "editorial": "에디토리얼",
    "soft": "소프트 톤",
    "street": "스트리트 톤",
}

RESULT_STATUSES = {"candidate", "selected", "excluded"}


def normalize_model_settings(payload: Mapping[str, Any] | None) -> dict[str, str]:
    raw = dict(DEFAULT_MODEL_SETTINGS)
    for key in DEFAULT_MODEL_SETTINGS:
        value = None if payload is None else payload.get(key)
        if isinstance(value, str) and value.strip():
            raw[key] = value.strip()
    return raw


def pose_label(model_settings: Mapping[str, Any] | None) -> str:
    settings = normalize_model_settings(model_settings)
    return POSE_LABELS.get(settings["pose"], settings["pose"])


def summarize_model_settings(model_settings: Mapping[str, Any] | None) -> str:
    settings = normalize_model_settings(model_settings)
    parts = [
        "여성 모델"
        if settings["gender"] == "female"
        else "남성 모델"
        if settings["gender"] == "male"
        else "유니섹스 모델",
        POSE_LABELS.get(settings["pose"], settings["pose"]),
        BACKGROUND_LABELS.get(settings["background"], settings["background"]),
        STYLE_TONE_LABELS.get(settings["styleTone"], settings["styleTone"]),
    ]
    return " / ".join(parts)


def build_prompt_text(
    *,
    top_name: str,
    bottom_name: str,
    outer_name: str | None,
    model_settings: Mapping[str, Any] | None,
    summary_tags: Sequence[str] | None = None,
) -> str:
    settings = normalize_model_settings(model_settings)
    parts = [
        f"{'female' if settings['gender'] == 'female' else settings['gender']} fashion model",
        f"wearing {top_name}",
        f"with {bottom_name}",
    ]
    if outer_name:
        parts.append(f"and {outer_name}")
    parts.append(f"{settings['pose']} pose")
    parts.append(f"{settings['background']} background")
    parts.append(f"{settings['styleTone']} styling")
    if summary_tags:
        parts.append(f"mood {', '.join(summary_tags[:3])}")
    return ", ".join(parts)


def normalize_generated_results(
    payload: Sequence[Mapping[str, Any]] | None,
    *,
    selected_result_id: str | None = None,
) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    if payload is None or isinstance(payload, (str, bytes, bytearray)):
        return normalized
    for index, result in enumerate(payload or [], start=1):
        result_id = str(result.get("id") or f"result-{index}").strip()
        if not result_id or result_id in seen:
            continue
        seen.add(result_id)
        image_path = result.get("imagePath") or result.get("image_path")
        status = str(result.get("status") or "candidate").strip().lower()
        if status not in RESULT_STATUSES:
            status = "candidate"
        normalized.append(
            {
                "id": result_id,
                "imagePath": str(image_path).strip() if isinstance(image_path, str) and image_path.strip() else None,
                "status": "selected" if selected_result_id and result_id == selected_result_id else status,
            }
        )

    if selected_result_id:
        for result in normalized:
            if result["id"] == selected_result_id:
                result["status"] = "selected"
            elif result["status"] == "selected":
                result["status"] = "candidate"
    return normalized


def selected_result_id_from_metadata(metadata: Mapping[str, Any] | None) -> str | None:
    if metadata is None:
        return None
    selected_result_id = metadata.get("selectedResultId")
    if isinstance(selected_result_id, str) and selected_result_id.strip():
        return selected_result_id.strip()
    generated_results = metadata.get("generatedResults")
    if isinstance(generated_results, Sequence) and not isinstance(generated_results, (str, bytes, bytearray)):
        for result in generated_results:
            if not isinstance(result, Mapping):
                continue
            if str(result.get("status") or "").strip().lower() == "selected":
                result_id = result.get("id")
                if isinstance(result_id, str) and result_id.strip():
                    return result_id.strip()
    return None


def selected_result_image_path(metadata: Mapping[str, Any] | None) -> str | None:
    selected_id = selected_result_id_from_metadata(metadata)
    generated_results = normalize_generated_results(
        metadata.get("generatedResults") if isinstance(metadata, Mapping) else None,
        selected_result_id=selected_id,
    )
    for result in generated_results:
        if result["status"] != "selected":
            continue
        image_path = result.get("imagePath")
        if isinstance(image_path, str) and image_path.strip():
            return image_path.strip()
    return None


def enrich_generated_results_for_output(metadata: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    selected_id = selected_result_id_from_metadata(metadata)
    results = normalize_generated_results(
        metadata.get("generatedResults") if isinstance(metadata, Mapping) else None,
        selected_result_id=selected_id,
    )
    output: list[dict[str, Any]] = []
    for result in results:
        image_path = result.get("imagePath")
        output.append(
            {
                "id": result["id"],
                "imagePath": image_path,
                "imageUrl": asset_url(image_path) if isinstance(image_path, str) else None,
                "status": result["status"],
            }
        )
    return output


def normalize_ai_metadata(
    payload: Mapping[str, Any] | None,
    *,
    generated_results: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    metadata = dict(payload or {})
    model_settings = normalize_model_settings(metadata.get("modelSettings"))
    metadata["builderVersion"] = int(metadata.get("builderVersion") or 5)
    metadata["workbenchMode"] = "ai"
    metadata["modelSettings"] = model_settings
    metadata["modelSettingsSummary"] = summarize_model_settings(model_settings)
    selected_id = selected_result_id_from_metadata(metadata)
    results_source = generated_results if generated_results is not None else metadata.get("generatedResults")
    metadata["generatedResults"] = normalize_generated_results(results_source, selected_result_id=selected_id)
    metadata["selectedResultId"] = (
        selected_id if selected_id and any(result["id"] == selected_id for result in metadata["generatedResults"]) else None
    )
    metadata["selectedResultImagePath"] = selected_result_image_path(metadata)
    prompt_text = metadata.get("promptText")
    metadata["promptText"] = prompt_text.strip() if isinstance(prompt_text, str) else ""
    return metadata


def create_compose_preview(
    *,
    top: Item,
    bottom: Item,
    outer: Item | None,
    model_settings: Mapping[str, Any] | None,
) -> dict[str, str]:
    settings = get_settings()
    normalized_settings = normalize_model_settings(model_settings)
    key = _workbench_key(
        top.source_item_id,
        bottom.source_item_id,
        outer.source_item_id if outer else "no-outer",
        normalized_settings,
    )
    preview_dir = settings.storage_dir / "outfits" / "workbench" / key
    preview_dir.mkdir(parents=True, exist_ok=True)
    preview_path = preview_dir / "composite.png"
    _render_compose_preview(preview_path, top=top, bottom=bottom, outer=outer, model_settings=normalized_settings)
    return {
        "compositeImagePath": storage_reference(preview_path),
        "compositeImageUrl": asset_url(storage_reference(preview_path)) or "",
        "poseLabel": pose_label(normalized_settings),
    }


def create_generated_results(
    *,
    top: Item,
    bottom: Item,
    outer: Item | None,
    model_settings: Mapping[str, Any] | None,
    prompt_text: str | None,
    summary_tags: Sequence[str] | None = None,
    variant_count: int = 4,
) -> dict[str, Any]:
    normalized_settings = normalize_model_settings(model_settings)
    composed = create_compose_preview(top=top, bottom=bottom, outer=outer, model_settings=normalized_settings)
    settings = get_settings()
    composite_path = resolve_local_asset_path(composed["compositeImagePath"]) or settings.placeholder_image_path
    workbench_dir = composite_path.parent
    generated_dir = workbench_dir / "generated"
    generated_dir.mkdir(parents=True, exist_ok=True)

    resolved_prompt = (
        prompt_text.strip()
        if isinstance(prompt_text, str) and prompt_text.strip()
        else build_prompt_text(
            top_name=item_display_name(top),
            bottom_name=item_display_name(bottom),
            outer_name=item_display_name(outer) if outer is not None else None,
            model_settings=normalized_settings,
            summary_tags=summary_tags,
        )
    )
    results: list[dict[str, Any]] = []
    for variant_index in range(max(1, min(variant_count, 6))):
        result_id = f"result-{variant_index + 1}"
        result_path = generated_dir / f"{result_id}.png"
        _render_generated_result(
            result_path,
            composite_path=composite_path,
            model_settings=normalized_settings,
            prompt_text=resolved_prompt,
            variant_index=variant_index,
        )
        results.append(
            {
                "id": result_id,
                "imagePath": storage_reference(result_path),
                "imageUrl": asset_url(storage_reference(result_path)),
                "status": "candidate",
            }
        )

    return {
        "compositeImagePath": composed["compositeImagePath"],
        "compositeImageUrl": composed["compositeImageUrl"],
        "promptText": resolved_prompt,
        "results": results,
    }


def persist_ai_workbench_assets(
    *,
    outfit_id: str,
    composite_image_path: str | None,
    metadata: Mapping[str, Any] | None,
) -> tuple[str | None, dict[str, Any]]:
    normalized = normalize_ai_metadata(metadata)
    settings = get_settings()
    outfit_dir = settings.storage_dir / "outfits" / outfit_id
    generated_dir = outfit_dir / "generated"
    outfit_dir.mkdir(parents=True, exist_ok=True)
    generated_dir.mkdir(parents=True, exist_ok=True)

    composite_source = resolve_local_asset_path(
        normalized.get("compositeImagePath") if normalized.get("compositeImagePath") else composite_image_path
    )
    if composite_source is None:
        composite_source = settings.placeholder_image_path
    final_composite_path = outfit_dir / "composite.png"
    _copy_asset(composite_source, final_composite_path)
    normalized["compositeImagePath"] = storage_reference(final_composite_path)

    persisted_results: list[dict[str, Any]] = []
    for result in normalized.get("generatedResults", []):
        result_path = result.get("imagePath")
        source_path = resolve_local_asset_path(result_path)
        if source_path is None:
            continue
        destination = generated_dir / f"{result['id']}.png"
        _copy_asset(source_path, destination)
        persisted_results.append(
            {
                "id": result["id"],
                "imagePath": storage_reference(destination),
                "status": result["status"],
            }
        )
    normalized["generatedResults"] = normalize_generated_results(
        persisted_results,
        selected_result_id=normalized.get("selectedResultId"),
    )
    normalized["selectedResultImagePath"] = selected_result_image_path(normalized)
    return storage_reference(final_composite_path), normalized


def item_display_name(item: Item | None) -> str:
    if item is None:
        return ""
    value = getattr(item, "operating_name", None)
    return value.strip() if isinstance(value, str) and value.strip() else item.sub_category


def resolve_local_asset_path(path: str | None) -> Path | None:
    if not path or not isinstance(path, str):
        return None
    settings = get_settings()
    normalized = path.replace("\\", "/").strip()
    if not normalized or normalized.startswith("http://") or normalized.startswith("https://"):
        return None
    candidate = Path(normalized)
    if candidate.is_absolute():
        return candidate
    if normalized.startswith("/assets/"):
        return settings.storage_dir / normalized.removeprefix("/assets/")
    if normalized.startswith("assets/"):
        return settings.storage_dir / normalized.removeprefix("assets/")
    if normalized.startswith("storage/"):
        return settings.storage_dir / normalized.removeprefix("storage/")
    return settings.project_root / normalized


def storage_reference(path: Path) -> str:
    settings = get_settings()
    resolved = path.resolve()
    try:
        relative = resolved.relative_to(settings.project_root)
        return relative.as_posix()
    except ValueError:
        try:
            return f"storage/{resolved.relative_to(settings.storage_dir).as_posix()}"
        except ValueError:
            return resolved.as_posix()


def asset_url(path: str | None) -> str | None:
    if not path:
        return None
    normalized = path.replace("\\", "/")
    if normalized.startswith("storage/"):
        return f"/assets/{normalized.removeprefix('storage/')}"
    if normalized.startswith("/assets/"):
        return normalized
    return normalized


def _workbench_key(*parts: Any) -> str:
    payload = json.dumps(parts, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _copy_asset(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.resolve() == destination.resolve():
        return
    shutil.copyfile(source, destination)


def _load_catalog_image(item: Item | None) -> Image.Image:
    settings = get_settings()
    candidate = None
    if item is not None:
        candidate = resolve_local_asset_path(item.local_image_path)
    source_path = candidate if candidate is not None and candidate.exists() else settings.placeholder_image_path
    return Image.open(source_path).convert("RGBA")


def _render_compose_preview(
    output_path: Path,
    *,
    top: Item,
    bottom: Item,
    outer: Item | None,
    model_settings: Mapping[str, Any],
) -> None:
    canvas = Image.new("RGBA", (1040, 1360), "#f5f1e7")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()

    draw.rounded_rectangle((40, 36, 1000, 1320), radius=42, fill="#fffdf8", outline="#d6d0c2", width=3)
    draw.text((74, 70), "코디 초안", fill="#3e433d", font=font)
    badge_text = pose_label(model_settings)
    draw.rounded_rectangle((784, 56, 944, 106), radius=18, fill="#dbe9df")
    draw.text((804, 72), badge_text, fill="#25543d", font=font)

    _paste_item_card(
        canvas,
        item=top,
        frame=(120, 170, 590, 620),
        title="상의",
        accent="#eef4eb",
    )
    _paste_item_card(
        canvas,
        item=bottom,
        frame=(120, 670, 590, 1120),
        title="하의",
        accent="#f3efe6",
    )

    if outer is not None:
        _paste_item_card(
            canvas,
            item=outer,
            frame=(648, 302, 910, 790),
            title="아우터",
            accent="#ece9f5",
        )
    else:
        draw.rounded_rectangle((648, 302, 910, 790), radius=28, fill="#fbfaf6", outline="#dad3c5", width=2)
        draw.text((690, 360), "아우터 없음", fill="#7c766d", font=font)
        draw.text((678, 390), "현재 코디는 상의/하의 기준으로 진행됩니다.", fill="#7c766d", font=font)

    draw.rounded_rectangle((648, 842, 910, 1120), radius=28, fill="#f4f0e8")
    draw.text((682, 882), "모델 설정", fill="#3e433d", font=font)
    draw.text((682, 918), summarize_model_settings(model_settings), fill="#6d6558", font=font)
    draw.text((682, 972), "선택한 상품 조합을 확인한 뒤", fill="#6d6558", font=font)
    draw.text((682, 998), "이미지 생성하기를 눌러주세요.", fill="#6d6558", font=font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="PNG")


def _paste_item_card(
    canvas: Image.Image,
    *,
    item: Item,
    frame: tuple[int, int, int, int],
    title: str,
    accent: str,
) -> None:
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    draw.rounded_rectangle(frame, radius=30, fill=accent, outline="#d7d1c7", width=2)
    image = _load_catalog_image(item)
    image_box = (frame[0] + 24, frame[1] + 54, frame[2] - 24, frame[3] - 76)
    fitted = ImageOps.fit(image, (image_box[2] - image_box[0], image_box[3] - image_box[1]), Image.Resampling.LANCZOS)
    canvas.alpha_composite(fitted, (image_box[0], image_box[1]))
    draw.text((frame[0] + 24, frame[1] + 18), title, fill="#304236", font=font)
    draw.text((frame[0] + 24, frame[3] - 48), item_display_name(item), fill="#304236", font=font)


def _render_generated_result(
    output_path: Path,
    *,
    composite_path: Path,
    model_settings: Mapping[str, Any],
    prompt_text: str,
    variant_index: int,
) -> None:
    base = Image.new("RGBA", (1200, 1500), _variant_background(variant_index))
    draw = ImageDraw.Draw(base)
    font = ImageFont.load_default()
    composite = Image.open(composite_path).convert("RGBA")
    composite = ImageOps.fit(composite, (760, 980), Image.Resampling.LANCZOS)
    composite = _variant_treatment(composite, variant_index)

    shadow = Image.new("RGBA", (820, 1040), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle((18, 18, 802, 1022), radius=42, fill=(0, 0, 0, 56))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    base.alpha_composite(shadow, (188, 210))

    panel = Image.new("RGBA", (820, 1040), (255, 255, 255, 238))
    panel_draw = ImageDraw.Draw(panel)
    panel_draw.rounded_rectangle((0, 0, 819, 1039), radius=42, fill=(255, 255, 255, 238))
    panel.alpha_composite(composite, (30, 30))
    base.alpha_composite(panel, (170, 192))

    accent = _variant_accent(variant_index)
    draw.ellipse((72, 86, 272, 286), fill=accent)
    draw.ellipse((950, 1120, 1110, 1280), fill=accent)
    draw.text((86, 90), f"LOOK {variant_index + 1:02d}", fill="#ffffff", font=font)
    draw.text((86, 132), pose_label(model_settings), fill="#ffffff", font=font)
    draw.text((174, 1266), "생성된 코디 이미지", fill="#27342c", font=font)
    draw.text((174, 1298), prompt_text[:72], fill="#516256", font=font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(output_path, format="PNG")


def _variant_background(variant_index: int) -> str:
    backgrounds = ["#efe4da", "#dde8f0", "#ebe6f3", "#e5efe4", "#f0ece3", "#e4e8ef"]
    return backgrounds[variant_index % len(backgrounds)]


def _variant_accent(variant_index: int) -> tuple[int, int, int, int]:
    accents = [
        (197, 120, 82, 180),
        (84, 128, 168, 188),
        (131, 104, 174, 188),
        (77, 138, 99, 188),
        (176, 140, 73, 188),
        (80, 98, 129, 188),
    ]
    return accents[variant_index % len(accents)]


def _variant_treatment(image: Image.Image, variant_index: int) -> Image.Image:
    if variant_index % 4 == 0:
        return ImageEnhance.Contrast(image).enhance(1.08)
    if variant_index % 4 == 1:
        overlay = Image.new("RGBA", image.size, (235, 226, 214, 40))
        return Image.alpha_composite(ImageEnhance.Color(image).enhance(0.94), overlay)
    if variant_index % 4 == 2:
        flipped = ImageOps.mirror(image)
        return Image.blend(image, flipped, 0.16)
    poster = ImageOps.posterize(image.convert("RGB"), 4).convert("RGBA")
    vignette = Image.new("L", image.size, 0)
    vignette_draw = ImageDraw.Draw(vignette)
    vignette_draw.ellipse((-80, -40, image.size[0] + 80, image.size[1] + 120), fill=255)
    vignette = ImageOps.invert(vignette).filter(ImageFilter.GaussianBlur(80))
    return Image.composite(poster, image, ImageChops.invert(vignette))
