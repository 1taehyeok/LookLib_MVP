def admin_headers(client):
    login = client.post("/admin/session/login", json={"username": "admin", "password": "looklib123"})
    assert login.status_code == 200
    token = login.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_public_alias_endpoints(client):
    items = client.get("/items")
    outfits = client.get("/outfits")
    assert items.status_code == 200
    assert outfits.status_code == 200
    assert len(items.json()["items"]) == 270
    assert len(outfits.json()["outfits"]) >= 1


def test_admin_item_and_outfit_flow(client):
    headers = admin_headers(client)
    items_response = client.get("/admin/items", headers=headers)
    assert items_response.status_code == 200
    items = items_response.json()["items"]
    top = next(item for item in items if item["category"] == "top")
    bottom = next(item for item in items if item["category"] == "bottom")
    outer = next(item for item in items if item["category"] == "outer")

    location_update = client.patch(
        f"/admin/items/{top['id']}/location",
        headers=headers,
        json={"display_zone": "Pilot-A", "display_rack": "A-01", "display_note": "Near entry"},
    )
    status_update = client.patch(
        f"/admin/items/{top['id']}/status",
        headers=headers,
        json={"availability_status": "low", "note": "Test low stock"},
    )
    assert location_update.status_code == 200
    assert status_update.status_code == 200

    create_outfit = client.post(
        "/admin/outfits",
        headers=headers,
        json={
            "title": "API Test Outfit",
            "top_item_id": top["id"],
            "bottom_item_id": bottom["id"],
            "outer_item_id": outer["id"],
            "summary_tags": ["pilot", "test"],
            "status": "published",
            "priority_rank": 99,
            "metadata": {"channel": "pytest"},
        },
    )
    assert create_outfit.status_code == 200
    outfit_id = create_outfit.json()["id"]

    publish = client.post(f"/admin/outfits/{outfit_id}/publish", headers=headers)
    archive = client.post(f"/admin/outfits/{outfit_id}/archive", headers=headers)
    reorder = client.post("/admin/outfits/reorder", headers=headers, json={"orderedIds": [outfit_id]})
    insights = client.get("/admin/insights/summary", headers=headers)

    assert publish.status_code == 200
    assert archive.status_code == 200
    assert reorder.status_code == 200
    assert insights.status_code == 200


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
