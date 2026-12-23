"""Загрузка списка признаков модели из artifacts/feature_names.json."""

from __future__ import annotations

import json
from pathlib import Path

_ARTIFACTS_DIR = Path(__file__).resolve().parents[2] / "artifacts"

FEATURE_NAMES_LIST: list[str] = json.loads(
    (_ARTIFACTS_DIR / "feature_names.json").read_text(encoding="utf-8")
)
FEATURE_NAMES: set[str] = set(FEATURE_NAMES_LIST)