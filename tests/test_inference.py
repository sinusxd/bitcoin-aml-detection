"""Тесты ML-инференса: /info, валидация 422 и пограничный пример borderline."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"


def test_info_threshold_and_description(client: TestClient) -> None:
    response = client.get("/info")
    data = response.json()

    assert response.status_code == 200
    assert data["features_count"] == 159
    assert data["model_version"] == "v1"
    assert isinstance(data["description"], str) and data["description"]
    assert data["threshold"] == pytest.approx(0.41702956)


def test_forward_invalid(client: TestClient) -> None:
    response = client.post("/forward", json={"features": {"local_1": 0.5}})

    assert response.status_code == 422


def test_forward_borderline_success(client: TestClient) -> None:
    data = json.loads((EXAMPLES_DIR / "borderline.json").read_text(encoding="utf-8"))
    response = client.post("/forward", json=data)
    result = response.json()

    assert response.status_code == 201
    assert result["predicted_class"] == 1
    assert result["score"] == pytest.approx(0.4293674)
