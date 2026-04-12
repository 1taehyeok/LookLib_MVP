from __future__ import annotations

from looklib_api.workbench import resolve_local_asset_path


def admin_headers(client):
    login = client.post("/admin/session/login", json={"username": "admin", "password": "looklib123"})
    assert login.status_code == 200
    token = login.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_public_alias_endpoints_include_builder_fields(client):
    items = client.get("/items")
    outfits = client.get("/outfits")
    assert items.status_code == 200
    assert outfits.status_code == 200
    payload = items.json()["items"]
    assert len(payload) == 270
    assert payload[0]["operatingName"]
    assert "stockCount" in payload[0]
    assert len(outfits.json()["outfits"]) >= 1


def test_admin_item_builder_filters_and_item_updates(client):
    headers = admin_headers(client)
    items_response = client.get("/admin/items", headers=headers)
    assert items_response.status_code == 200
    items = items_response.json()["items"]
    top = next(item for item in items if item["category"] == "top")

    filtered = client.get(
        "/admin/items",
        headers=headers,
        params={
            "role": "top",
            "gender": top["gender"],
            "mood": top["tags"]["mood"][0]["slug"],
            "tpo": top["tags"]["tpo"][0]["slug"],
            "colorTone": top["colorTone"],
            "limit": 8,
        },
    )
    assert filtered.status_code == 200
    filtered_items = filtered.json()["items"]
    assert filtered_items
    assert len(filtered_items) <= 8
    assert all(item["category"] == "top" for item in filtered_items)

    patched_item = client.patch(
        f"/admin/items/{top['id']}",
        headers=headers,
        json={"operatingName": "Pilot Friendly Top"},
    )
    assert patched_item.status_code == 200
    assert patched_item.json()["operatingName"] == "Pilot Friendly Top"

    stock_update = client.patch(
        f"/admin/items/{top['id']}/status",
        headers=headers,
        json={"stockCount": 1, "note": "last unit"},
    )
    assert stock_update.status_code == 200
    assert stock_update.json()["stockCount"] == 1
    assert stock_update.json()["availabilityStatus"] == "low"


def test_ai_workbench_endpoints_and_publish_validation(client):
    headers = admin_headers(client)
    items = client.get("/admin/items", headers=headers).json()["items"]
    top = next(item for item in items if item["category"] == "top")
    bottom = next(item for item in items if item["category"] == "bottom")
    outer = next(item for item in items if item["category"] == "outer")

    recommendations = client.post(
        "/admin/outfits/recommendation-candidates",
        headers=headers,
        json={"topItemId": top["id"], "targetRole": "bottom", "limit": 4},
    )
    assert recommendations.status_code == 200
    recommendation_payload = recommendations.json()
    assert recommendation_payload["targetRole"] == "bottom"
    assert recommendation_payload["candidates"]
    assert all(candidate["item"]["category"] == "bottom" for candidate in recommendation_payload["candidates"])

    compose = client.post(
        "/admin/outfits/compose-preview",
        headers=headers,
        json={
            "topItemId": top["id"],
            "bottomItemId": bottom["id"],
            "modelSettings": {"gender": "female", "pose": "walking", "background": "studio", "styleTone": "basic"},
        },
    )
    assert compose.status_code == 200
    compose_payload = compose.json()
    assert compose_payload["poseLabel"]
    compose_path = resolve_local_asset_path(compose_payload["compositeImagePath"])
    assert compose_path is not None and compose_path.exists()

    generated = client.post(
        "/admin/outfits/generate-results",
        headers=headers,
        json={
          "topItemId": top["id"],
          "bottomItemId": bottom["id"],
          "outerItemId": outer["id"],
          "modelSettings": {"gender": "female", "pose": "walking", "background": "studio", "styleTone": "basic"},
          "summaryTags": ["Casual", "Work"],
          "variantCount": 4,
        },
    )
    assert generated.status_code == 200
    generated_payload = generated.json()
    assert generated_payload["promptText"]
    assert len(generated_payload["results"]) == 4
    assert [entry["id"] for entry in generated_payload["results"]] == ["result-1", "result-2", "result-3", "result-4"]
    assert all(resolve_local_asset_path(entry["imagePath"]).exists() for entry in generated_payload["results"])

    invalid_publish_create = client.post(
        "/admin/outfits",
        headers=headers,
        json={
            "title": "AI Workbench Draft",
            "topItemId": top["id"],
            "bottomItemId": bottom["id"],
            "outerItemId": outer["id"],
            "heroImagePath": generated_payload["compositeImagePath"],
            "summaryTags": ["Casual", "Work"],
            "metadata": {
                "workbenchMode": "ai",
                "modelSettings": {"gender": "female", "pose": "walking", "background": "studio", "styleTone": "basic"},
                "promptText": generated_payload["promptText"],
                "generatedResults": [
                    {"id": entry["id"], "imagePath": entry["imagePath"], "status": "candidate"}
                    for entry in generated_payload["results"]
                ],
                "compositeImagePath": generated_payload["compositeImagePath"],
            },
        },
    )
    assert invalid_publish_create.status_code == 200
    draft_outfit = invalid_publish_create.json()
    assert draft_outfit["heroImagePath"].endswith("/composite.png")

    blocked_publish = client.post(f"/admin/outfits/{draft_outfit['id']}/publish", headers=headers)
    assert blocked_publish.status_code == 422
    assert "selectedResultImagePath" in blocked_publish.json()["details"]["missingFields"]

    patched_outfit = client.patch(
        f"/admin/outfits/{draft_outfit['id']}",
        headers=headers,
        json={
            "title": "AI Workbench Draft",
            "topItemId": top["id"],
            "bottomItemId": bottom["id"],
            "outerItemId": outer["id"],
            "heroImagePath": generated_payload["compositeImagePath"],
            "summaryTags": ["Casual", "Work"],
            "metadata": {
                "workbenchMode": "ai",
                "modelSettings": {"gender": "female", "pose": "walking", "background": "studio", "styleTone": "basic"},
                "promptText": generated_payload["promptText"],
                "selectedResultId": "result-1",
                "generatedResults": [
                    {"id": entry["id"], "imagePath": entry["imagePath"], "status": "selected" if entry["id"] == "result-1" else "candidate"}
                    for entry in generated_payload["results"]
                ],
                "compositeImagePath": generated_payload["compositeImagePath"],
            },
        },
    )
    assert patched_outfit.status_code == 200
    assert patched_outfit.json()["selectedResultImagePath"].endswith("/generated/result-1.png")

    publish = client.post(f"/admin/outfits/{draft_outfit['id']}/publish", headers=headers)
    assert publish.status_code == 200
    published_outfit = publish.json()
    assert published_outfit["selectedResultImagePath"].endswith("/generated/result-1.png")
    assert published_outfit["selectedResultImageUrl"].endswith("/generated/result-1.png")

    legacy_outfit = client.post(
        "/admin/outfits",
        headers=headers,
        json={
            "title": "Legacy Outfit",
            "topItemId": top["id"],
            "bottomItemId": bottom["id"],
            "summaryTags": ["legacy"],
        },
    )
    assert legacy_outfit.status_code == 200
    legacy_publish = client.post(f"/admin/outfits/{legacy_outfit.json()['id']}/publish", headers=headers)
    assert legacy_publish.status_code == 200


def test_tablet_flow_and_validation(client):
    session_response = client.post("/tablet/session/start", json={"channel": "tablet"})
    assert session_response.status_code == 200
    session_id = session_response.json()["sessionId"]

    filters = client.get("/tablet/filters")
    outfits = client.get("/tablet/outfits")
    assert filters.status_code == 200
    assert outfits.status_code == 200
    outfit = outfits.json()["outfits"][0]
    primary_item = outfit["items"][0]["item"]

    location = client.get(f"/tablet/items/{primary_item['id']}/location")
    event = client.post(
        "/tablet/events",
        json={
            "session_id": session_id,
            "event_type": "location_lookup",
            "outfit_id": outfit["id"],
            "item_id": primary_item["id"],
            "event_value": {"zone": primary_item["displayZone"]},
        },
    )
    bad_event = client.post("/tablet/events", json={"session_id": "missing", "event_type": "interest"})

    assert location.status_code == 200
    assert event.status_code == 200
    assert bad_event.status_code == 404
