"""Тесты FastAPI-сервиса: /info, /health, /forward, /history, /stats, JWT."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient


def test_info(client: TestClient) -> None:
    response = client.get("/info")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "Bitcoin AML Detection API"
    assert body["features_count"] == 159
    assert isinstance(body["model_name"], str)
    assert isinstance(body["model_version"], str)
    assert 0.0 <= body["threshold"] <= 1.0


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_forward_success(
    client: TestClient,
    illicit_payload: dict[str, Any],
    licit_payload: dict[str, Any],
) -> None:
    resp_illicit = client.post("/forward", json=illicit_payload)
    assert resp_illicit.status_code == 201
    data_illicit = resp_illicit.json()
    assert data_illicit["id"] == 1
    assert data_illicit["predicted_class"] == 1
    assert 0.0 <= data_illicit["score"] <= 1.0
    assert data_illicit["latency_ms"] >= 0.0

    resp_licit = client.post("/forward", json=licit_payload)
    assert resp_licit.status_code == 201
    data_licit = resp_licit.json()
    assert data_licit["id"] == 2
    assert data_licit["predicted_class"] == 0
    assert 0.0 <= data_licit["score"] <= 1.0
    assert data_licit["latency_ms"] >= 0.0


def test_forward_validation_422_missing_features(client: TestClient) -> None:
    response = client.post("/forward", json={"features": {"agg_1": 0.1}})
    assert response.status_code == 422


def test_forward_validation_422_extra_feature(
    client: TestClient,
    illicit_payload: dict[str, Any],
) -> None:
    bad_features = dict(illicit_payload["features"])
    bad_features["unexpected_feature"] = 1.0
    response = client.post("/forward", json={"features": bad_features})
    assert response.status_code == 422


def test_forward_validation_422_invalid_type(client: TestClient) -> None:
    response = client.post("/forward", json={"features": "not-a-dict"})
    assert response.status_code == 422


def test_token_auth_success_and_401(client: TestClient) -> None:
    ok_resp = client.post("/token", data={"username": "admin", "password": "admin123"})
    assert ok_resp.status_code == 200
    payload = ok_resp.json()
    assert payload["token_type"] == "bearer"
    assert isinstance(payload["access_token"], str) and payload["access_token"]

    bad_pass = client.post("/token", data={"username": "admin", "password": "wrong"})
    assert bad_pass.status_code == 401

    bad_user = client.post("/token", data={"username": "nobody", "password": "admin123"})
    assert bad_user.status_code == 401


def test_history_pagination_filtering_and_detail_404(
    client: TestClient,
    illicit_payload: dict[str, Any],
    licit_payload: dict[str, Any],
) -> None:
    empty = client.get("/history")
    assert empty.status_code == 200
    assert empty.json()["total"] == 0
    assert empty.json()["items"] == []

    first_id = client.post("/forward", json=illicit_payload).json()["id"]
    client.post("/forward", json=licit_payload)

    page = client.get("/history", params={"limit": 1, "offset": 0})
    assert page.status_code == 200
    assert page.json()["total"] == 2
    assert len(page.json()["items"]) == 1

    only_illicit = client.get("/history", params={"predicted_class": 1})
    assert only_illicit.status_code == 200
    assert only_illicit.json()["total"] == 1
    assert only_illicit.json()["items"][0]["predicted_class"] == 1

    detail = client.get(f"/history/{first_id}")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["id"] == first_id
    assert len(detail_body["features"]) == 159
    assert detail_body["latency_ms"] >= 0.0

    not_found = client.get("/history/999999")
    assert not_found.status_code == 404

    bad_limit = client.get("/history", params={"limit": 0})
    assert bad_limit.status_code == 422


def test_delete_history_jwt_protection(
    client: TestClient,
    illicit_payload: dict[str, Any],
    licit_payload: dict[str, Any],
    admin_headers: dict[str, str],
    user_headers: dict[str, str],
) -> None:
    client.post("/forward", json=illicit_payload)
    client.post("/forward", json=licit_payload)

    no_token = client.delete("/history")
    assert no_token.status_code == 401

    invalid_token = client.delete(
        "/history",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert invalid_token.status_code == 401

    forbidden = client.delete("/history", headers=user_headers)
    assert forbidden.status_code == 403

    filtered_delete = client.delete(
        "/history",
        params={"predicted_class": 0},
        headers=admin_headers,
    )
    assert filtered_delete.status_code == 200
    assert filtered_delete.json() == {"deleted": 1}
    assert client.get("/history").json()["total"] == 1

    full_delete = client.delete("/history", headers=admin_headers)
    assert full_delete.status_code == 200
    assert full_delete.json() == {"deleted": 1}
    assert client.get("/history").json()["total"] == 0


def test_stats_empty_and_populated(
    client: TestClient,
    illicit_payload: dict[str, Any],
    licit_payload: dict[str, Any],
) -> None:
    empty_resp = client.get("/stats")
    assert empty_resp.status_code == 200
    empty = empty_resp.json()
    assert empty["total_predictions"] == 0
    assert empty["illicit_count"] == 0
    assert empty["licit_count"] == 0
    assert empty["illicit_rate"] is None
    assert empty["avg_score"] is None
    assert empty["latency"] == {
        "min_ms": None,
        "mean_ms": None,
        "p50_ms": None,
        "p95_ms": None,
        "p99_ms": None,
        "max_ms": None,
    }

    client.post("/forward", json=illicit_payload)
    client.post("/forward", json=illicit_payload)
    client.post("/forward", json=licit_payload)

    resp = client.get("/stats")
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["total_predictions"] == 3
    assert stats["illicit_count"] == 2
    assert stats["licit_count"] == 1
    assert stats["illicit_rate"] == pytest.approx(2 / 3, rel=1e-4)
    assert 0.0 <= stats["avg_score"] <= 1.0

    latency = stats["latency"]
    assert latency["min_ms"] >= 0.0
    assert latency["min_ms"] <= latency["p50_ms"] <= latency["p95_ms"] <= latency["p99_ms"]
    assert latency["p99_ms"] <= latency["max_ms"]
    assert latency["min_ms"] <= latency["mean_ms"] <= latency["max_ms"]

    filtered_empty = client.get("/stats", params={"model_name": "nonexistent_model"})
    assert filtered_empty.status_code == 200
    assert filtered_empty.json()["total_predictions"] == 0


def test_openapi_schema(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for expected in ("/info", "/health", "/forward", "/history", "/stats", "/token"):
        assert expected in paths
