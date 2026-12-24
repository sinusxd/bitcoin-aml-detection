"""Однократное обучение KNN и сохранение артефактов для сервиса.

Запуск из корня репозитория:
    uv run python scripts/train_and_save.py

Скрипт не входит в Docker-образ: он нужен только для генерации artifacts/.
"""

from __future__ import annotations

import json
from pathlib import Path
import joblib
import pandas as pd
from bitcoin_aml_detection.data import load_txs
from bitcoin_aml_detection.feature_sets import find_threshold, get_feature_sets, get_metrics, split_by_time
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import QuantileTransformer

# --- параметры лучшей модели из ноутбука (раздел 2) ---
MODEL_NAME = "knn_159_qtn_k21_distance_manhattan"
MODEL_VERSION = "v1"
N_NEIGHBORS = 21
WEIGHTS = "distance"
METRIC = "manhattan"
RANDOM_STATE = 42

ARTIFACTS_DIR = Path("artifacts")
ARTIFACTS_DIR.mkdir(exist_ok=True)


def main() -> None:
    df = load_txs()
    train, val, test = split_by_time(df)

    cols_159 = get_feature_sets(train)["without_time_159"]
    X_train = train[cols_159]
    y_train = train["y"]

    pipeline = Pipeline([
        ("scaler", QuantileTransformer(output_distribution="normal", random_state=RANDOM_STATE)),
        ("knn", KNeighborsClassifier(
            n_neighbors=N_NEIGHBORS,
            weights=WEIGHTS,
            metric=METRIC,
            n_jobs=-1,
        )),
    ])
    pipeline.fit(X_train, y_train)

    # подбираем порог на валидации по максимуму F1
    val_score = pipeline.predict_proba(val[cols_159])[:, 1]
    threshold = float(find_threshold(val["y"], val_score))

    # обучение на шагах 1-34
    train_full = pd.concat([train, val])
    pipeline.fit(train_full[cols_159], train_full["y"])

    # --- сохраняем артефакты ---
    joblib.dump(pipeline, ARTIFACTS_DIR / "knn_pipeline.joblib", compress=3)

    (ARTIFACTS_DIR / "feature_names.json").write_text(
        json.dumps(cols_159, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    meta = {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "threshold": threshold,
        "features_count": len(cols_159),
        "n_neighbors": N_NEIGHBORS,
        "weights": WEIGHTS,
        "metric": METRIC,
    }
    (ARTIFACTS_DIR / "model_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # контрольная проверка на test: должно совпасть с ноутбуком
    test_score = pipeline.predict_proba(test[cols_159])[:, 1]
    test_pred = (test_score >= threshold).astype(int)
    metrics = get_metrics(test["y"], test_pred, test_score)

    print("Сохранено в artifacts/:")
    print(f"  knn_pipeline.joblib  ({len(cols_159)} признаков)")
    print("  feature_names.json")
    print("  model_meta.json")
    print()
    print("Контроль на test (ожидаем PR-AUC ≈ 0.7784):")
    print(f"  threshold = {threshold:.4f}")
    for name, value in metrics.items():
        print(f"  {name} = {value:.4f}")


if __name__ == "__main__":
    main()