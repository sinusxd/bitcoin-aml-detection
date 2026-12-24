import json
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_info() -> None:
    response = client.get("/info")
    data = response.json()

    assert response.status_code == 200
    assert data["features_count"] == 159
    assert data["model_version"] == "v1"
    assert data["threshold"] == pytest.approx(0.41702956)


def test_forward_invalid() -> None:
    response = client.post("/forward", json={"features": {"local_1": 0.5}})

    assert response.status_code == 422


def test_forward_success() -> None:
    with open("examples/borderline.json") as f:
        data = json.load(f)

    with patch("app.routers.forward.save_prediction") as save:
        save.return_value.id = 1
        response = client.post("/forward", json=data)

    result = response.json()

    assert response.status_code == 201
    assert result["predicted_class"] == 1
    assert result["score"] == pytest.approx(0.4293674)