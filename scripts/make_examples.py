"""Одноразовая генерация examples/*.json из датасета.

Запуск из корня репозитория:
    uv run python scripts/make_examples.py

Скрипт не входит в Docker-образ: он нужен только для подготовки примеров.
"""

from __future__ import annotations

import json
from pathlib import Path

from bitcoin_aml_detection.data import load_txs
from bitcoin_aml_detection.feature_sets import get_feature_sets, split_by_time

EXAMPLES_DIR = Path("examples")
EXAMPLES_DIR.mkdir(exist_ok=True)


def main() -> None:
    df = load_txs()
    train, _val, test = split_by_time(df)
    cols_159 = get_feature_sets(train)["without_time_159"]

    # 1. test, illicit
    illicit = test[test["label"] == "illicit"].iloc[0]
    _dump(illicit, cols_159, "test_illicit.json")

    # 2. test, licit
    licit = test[test["label"] == "licit"].iloc[0]
    _dump(licit, cols_159, "test_licit.json")

    # 3. unknown (метки нет)
    unknown = df[df["label"] == "unknown"].iloc[0]
    _dump(unknown, cols_159, "unknown.json")

    # 4. пограничный случай
    borderline = test.loc[150181]
    _dump(borderline, cols_159, "borderline.json")

    print("Создано:")
    for name in ["test_illicit.json", "test_licit.json", "unknown.json", "borderline.json"]:
        print(f"  examples/{name}")


def _dump(row, cols: list[str], filename: str) -> None:
    features = {c: float(row[c]) for c in cols}
    (EXAMPLES_DIR / filename).write_text(
        json.dumps({"features": features}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()