"""Однократное обучение KNN и сохранение артефактов для сервиса.

Запуск из корня репозитория:
    uv run python scripts/train_and_save.py

Скрипт не входит в Docker-образ: он нужен только для генерации artifacts/.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
from bitcoin_aml_detection.data import load_txs
from bitcoin_aml_detection.feature_sets import get_feature_sets, split_by_time
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import QuantileTransformer

# --- параметры лучшей модели из ноутбука (раздел 2) ---
MODEL_NAME = "knn_159_qtn_k21_distance_manhattan"
MODEL_VERSION = "v1"
THRESHOLD = 0.4170  # подобран на val по максимуму F1, см. ноутбук
N_NEIGHBORS = 21
WEIGHTS = "distance"
METRIC = "manhattan"
RANDOM_STATE = 42

ARTIFACTS_DIR = Path("artifacts")
ARTIFACTS_DIR.mkdir(exist_ok=True)


def main() -> None:
    df = load_txs()
    train, val, _test = split_by_time(df)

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

    # --- сохраняем артефакты ---
    joblib.dump(pipeline, ARTIFACTS_DIR / "knn_pipeline.joblib")

    (ARTIFACTS_DIR / "feature_names.json").write_text(
        json.dumps(cols_159, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    meta = {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "threshold": THRESHOLD,
        "features_count": len(cols_159),
        "n_neighbors": N_NEIGHBORS,
        "weights": WEIGHTS,
        "metric": METRIC,
    }
    (ARTIFACTS_DIR / "model_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # --- контрольная проверка на val: должно совпасть с ноутбуком ---
    from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score

    val_score = pipeline.predict_proba(val[cols_159])[:, 1]
    val_pred = (val_score >= THRESHOLD).astype(int)

    print("Сохранено в artifacts/:")
    print(f"  knn_pipeline.joblib  ({len(cols_159)} признаков)")
    print(f"  feature_names.json")
    print(f"  model_meta.json")
    print()
    print("Контроль на val (ожидаем PR-AUC ≈ 0.9528):")
    print(f"  PR-AUC    = {average_precision_score(val['y'], val_score):.4f}")
    print(f"  precision = {precision_score(val['y'], val_pred):.4f}")
    print(f"  recall    = {recall_score(val['y'], val_pred):.4f}")
    print(f"  F1        = {f1_score(val['y'], val_pred):.4f}")


if __name__ == "__main__":
    main()