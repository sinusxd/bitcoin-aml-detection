import numpy as np
from bitcoin_aml_detection.data import FEATURES
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve, precision_score, recall_score

# Шесть признаков, почти повторяющих номер шага (найдены в EDA, проверены на train в 03_ml_data_metrics)
TIME_FEATURES = ["agg_8", "agg_43", "agg_10", "agg_7", "agg_46", "agg_44"]


def split_by_time(txs):
    """Размеченные транзакции для обучения, валидации и теста"""
    labeled = txs.loc[txs["y"].notna()].copy()
    labeled["y"] = labeled["y"].astype(int)
    step = labeled["time_step"]
    train = labeled.loc[step.between(1, 24)]
    val = labeled.loc[step.between(25, 34)]
    test = labeled.loc[step.between(35, 49)]
    return train, val, test


def get_feature_sets(train):
    """Возвращает словарь с тремя наборами признаков, топ-10 выбирается только по трейну"""
    X = train[FEATURES]

    medians = X.groupby(train["y"]).median()
    median_gap = (medians.loc[1] - medians.loc[0]).abs()
    iqr = X.quantile(0.75) - X.quantile(0.25)
    scale = iqr.where(iqr != 0, X.std())
    # У константного признака обе медианы совпадают, его оценка равна нулю
    scores = median_gap.div(scale.where(scale != 0)).fillna(0)

    return {
        "all_165": FEATURES.copy(),
        "without_time_159": [col for col in FEATURES if col not in TIME_FEATURES],
        "top_10": scores.nlargest(10).index.tolist(),
    }


def find_threshold(y_true, y_score):
    """Порог вероятности illicit, при котором F1 максимален. Подбирается только на валидации"""
    precision, recall, thresholds = precision_recall_curve(y_true, y_score)
    # У precision и recall на один элемент больше, чем у thresholds
    precision, recall = precision[:-1], recall[:-1]
    f1 = 2 * precision * recall / (precision + recall + 1e-12)
    return thresholds[np.argmax(f1)]


def get_metrics(y_true, y_pred, y_score):
    """y_score содержит вероятности класса illicit (1), y_pred содержит метки 0/1"""
    return {
        "PR-AUC": average_precision_score(y_true, y_score),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "F1": f1_score(y_true, y_pred, zero_division=0),
    }


def evaluate_on_val(model, train, val, cols):
    """Обучает модель на train и возвращает метрики и порог на валидации"""
    model.fit(train[cols], train["y"])
    y_score = model.predict_proba(val[cols])[:, 1]

    threshold = find_threshold(val["y"], y_score)
    y_pred = (y_score >= threshold).astype(int)

    metrics = get_metrics(val["y"], y_pred, y_score)
    metrics["threshold"] = threshold
    return metrics