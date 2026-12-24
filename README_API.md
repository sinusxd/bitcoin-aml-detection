# Bitcoin AML Detection API

FastAPI-сервис для инференса модели классификации Bitcoin-транзакций (Elliptic dataset).
Принимает 159 признаков транзакции, возвращает предсказанный класс (`illicit`/`licit`) и вероятность, сохраняет историю предсказаний в PostgreSQL.

## Модель

- **Модель:** KNN (`k=21`, `weights=distance`, `metric=manhattan`) с предобработкой `QuantileTransformer`.
- **Признаки:** 159 признаков (без шести, коррелирующих с `time_step`).
- **Порог классификации:** `0.417` (подобран на валидации по максимуму F1).
- **Артефакты:** `artifacts/knn_pipeline.joblib`, `artifacts/feature_names.json`, `artifacts/model_meta.json`.

Модель уже в репозитории, генерировать ничего не нужно.

## Требования

- Docker и Docker Compose.
- (Опционально, для локальной разработки) Python 3.10 и `uv`.

## Запуск

1. Создайте `.env` из примера и сгенерируйте секрет для JWT:

```bash
cp .env.example .env
# вставьте в .env результат команды:
openssl rand -hex 32
```

**Переменные окружения**
| Переменная | Назначение | Пример |
| --- | --- | --- |
| `JWT_SECRET` | Секрет для подписи JWT (≥ 32 байт) | openssl rand -hex 32 |
| `DATABASE_URL` | Адрес PostgreSQL | postgresql+asyncpg://postgres:pass@db:5432/app |
| `ADMIN_PASSWORD` | Пароль пользователя admin | admin123 |
| `USER_PASSWORD` | Пароль пользователя user | user123 |

В Docker Compose `DATABASE_URL` переопределяется на сервис `db` (см. `docker-compose.yml`).  
  
Пароли задаются через `.env` (`ADMIN_PASSWORD`, `USER_PASSWORD`) и применяются при **первом** создании пользователей.
Если пользователи уже созданы, смена `.env` не обновит их пароли. Чтобы применить новые пароли, пересоздайте базу:
`docker compose down -v && docker compose up -d --build`
(это удалит историю предсказаний).

2. Поднимите стек:

```bash
docker compose up -d --build
```
`docker compose up` применяет миграции `Alembic` (`alembic upgrade head`) и запускает `uvicorn`.
При первом старте создаются демонстрационные пользователи admin и user.

3. Проверьте, что сервис поднялся:

```bash
docker compose ps
docker compose logs api | tail -20
```
Ожидаем: db — healthy, api — Up, в логах Application startup complete.

4. Откройте Swagger UI: http://127.0.0.1:8000/docs

## Демонстрационные пользователи
Создаются при первом запуске (в lifespan), пароли берутся из `.env`:

| Пользователь | Пароль (по умолчанию) | Роль | Права |
| --- | --- | --- | --- |
| `admin` | admin123 | admin | смотреть историю, удалять историю |
| `user` | user123 | user | смотреть историю |

Пароли в БД хранятся в виде argon2-хешей.

## Эндпоинты
| Метод | Путь | Описание | Доступ |
| --- | --- | --- | --- |
| `GET` | `/info` | Информация о сервисе и модели | без токена |
| `GET` | `/health` | Проверка работоспособности | без токена |
| `POST` | `/forward` | Предсказание по 159 признакам, сохранение в историю | без токена |
| `POST` | `/token` | Выдача JWT по username и password | без токена |
| `GET` | `/history` | История предсказаний с фильтрами и пагинацией | без токена |
| `GET` | `/history/{id}` | Одно предсказание по id | без токена |
| `DELETE` | `/history` | Удаление всей истории (с фильтрами) | только admin |
| `GET` | `/stats` | Статистика вызовов и квантили времени ответа | без токена |

### `POST /forward`
Тело запроса — JSON с полем features (словарь из 159 признаков):
```json
{"features": {"agg_1": -0.17, "agg_2": -0.20, "...": 0.0}}
```

Пример ответа (201):
```json
{
  "id": 1,
  "score": 0.9594008143131896,
  "predicted_class": 1,
  "threshold": 0.417,
  "model_name": "knn_159_qtn_k21_distance_manhattan",
  "model_version": "v1"
}
```

Если в features не хватает признаков или есть лишние — 422.

### `GET /history`
Параметры:
- `predicted_class` — фильтр по классу (0 или 1).
- `model_name` — фильтр по имени модели.
- `limit` — размер страницы (1–100, по умолчанию 10).
- `offset` — смещение (≥ 0, по умолчанию 0).

Сортировка — по id (устойчивая). При limit <= 0 или offset < 0 — 422.

Пример ответа:
```json
{
  "total": 2,
  "limit": 10,
  "offset": 0,
  "items": [
    {"id": 1, "created_at": "...", "model_name": "...", "model_version": "v1",
     "threshold": 0.417, "score": 0.959, "predicted_class": 1},
    {"id": 2, "created_at": "...", "model_name": "...", "model_version": "v1",
     "threshold": 0.417, "score": 0.0, "predicted_class": 0}
  ]
}
```

### `DELETE /history`
Требует заголовок `Authorization: Bearer <token>` с токеном пользователя с ролью `admin`.
Без токена — 401, с токеном user — 403. Поддерживает те же фильтры, что и `GET /history`.

Пример ответа:
```json
{"deleted": 2}
```

### `GET /info`
Возвращает описание сервиса и модели.

Ответ (200):
```json
{"service":"Bitcoin AML Detection API","description":"Классификация Bitcoin-транзакций с помощью KNN и оценка вероятности класса illicit","model_name":"knn_159_qtn_k21_distance_manhattan","model_version":"v1","threshold":0.41702956410367775,"features_count":159}
```

### `GET /health`
Проверка работоспособности. Возвращает {"status": "ok"} (200).

### `POST /token`
Принимает `username` и `password` в формате `application/x-www-form-urlencoded` (стандартная форма OAuth2, в Swagger — кнопка Authorize).
Возвращает {"access_token": "...", "token_type": "bearer"} (200).
При неверных учётных данных — 401.

### `GET /history/{id}`
Возвращает одно предсказание по id, включая все 159 признаков (features) и время инференса (`latency_ms`).
Если записи с таким id нет — 404.

### `GET /stats`
Возвращает агрегированную статистику вызовов `POST /forward` (общее количество, распределение по классам, средний `score`) и квантили времени ответа (`min_ms`, `mean_ms`, `p50_ms`, `p95_ms`, `p99_ms`, `max_ms`). Поддерживает опциональный фильтр `model_name`.

Пример ответа (200):
```json
{
  "total_predictions": 3,
  "illicit_count": 2,
  "licit_count": 1,
  "illicit_rate": 0.666667,
  "avg_score": 0.639601,
  "latency": {
    "min_ms": 12.4,
    "mean_ms": 14.1,
    "p50_ms": 13.8,
    "p95_ms": 15.9,
    "p99_ms": 16.1,
    "max_ms": 16.2
  }
}
```


## Примеры curl

Все примеры выполняются из корня репозитория.

### `/info`
```bash
curl -s http://127.0.0.1:8000/info
```

Ожидаемый ответ:
```json
{"service":"Bitcoin AML Detection API","description":"Классификация Bitcoin-транзакций с помощью KNN и оценка вероятности класса illicit","model_name":"knn_159_qtn_k21_distance_manhattan","model_version":"v1","threshold":0.41702956410367775,"features_count":159}
```

### `/health`
```bash
curl -s http://127.0.0.1:8000/health
```

Ожидаемый ответ:
```json
{"status": "ok"}
```

### `/forward` на примере мошеннической транзакции
```bash
curl -s -X POST http://127.0.0.1:8000/forward \
-H "Content-Type: application/json" \
-d @examples/test_illicit.json
```

Ожидаемый ответ (201):
```json
{"id":1,"score":0.9594008143131896,"predicted_class":1,"threshold":0.417,"model_name":"knn_159_qtn_k21_distance_manhattan","model_version":"v1"}
```

### `/forward` на примере легальной транзакции
```bash
curl -s -X POST http://127.0.0.1:8000/forward \
-H "Content-Type: application/json" \
-d @examples/test_licit.json
```

Ожидаемый ответ (201): predicted_class: 0, score: 0.0.

### `/token`
```bash
ADMIN_TOKEN=$(curl -s -X POST http://127.0.0.1:8000/token \
-d "username=admin&password=admin123" | jq -r .access_token)
echo $ADMIN_TOKEN
```

Ожидаемый ответ: JWT-строка.

### `/history`
```bash
curl -s "http://127.0.0.1:8000/history?limit=10&offset=0"
```

### `DELETE /history` (только admin)
```bash
curl -s -X DELETE http://127.0.0.1:8000/history \
-H "Authorization: Bearer $ADMIN_TOKEN"
```

Пример ответа: 
```json
{"deleted": 2}
```
Без токена — 401, с токеном user — 403.

### `GET /history/{id}`
Возвращает одно предсказание по `id`, включая все 159 признаков (`features`).
Если записи с таким `id` нет — 404.

Пример запроса:
```bash
curl -s http://127.0.0.1:8000/history/1
```
Пример ответа (200):
```json
{
  "id": 1,
  "created_at": "2026-12-23T14:49:44.451584",
  "model_name": "knn_159_qtn_k21_distance_manhattan",
  "model_version": "v1",
  "threshold": 0.417,
  "score": 0.9594008143131896,
  "predicted_class": 1,
  "features": {
    "agg_1": -0.1702173418628549,
    "agg_2": -0.20241414658958,
    "...": 0.0
  }
}
```
Пример с несуществующим id (404):
```bash
curl -s -i http://127.0.0.1:8000/history/999
```
`HTTP/1.1 404 Not Found`
```json
{"detail":"prediction not found"}
```

## Миграции
При обычном запуске (`docker compose up -d --build`) миграции применяются автоматически:
`command` в `docker-compose.yml` выполняет `alembic upgrade head` перед стартом `uvicorn`.

Ручные команды ниже нужны, если применить миграции отдельно (например, после добавления новой миграции в уже запущенный стек или для отладки).

Вручную:
```bash
docker compose exec api alembic upgrade head
```

Через одноразовый контейнер:
```bash
docker compose run --rm api alembic upgrade head
```

## Тесты, линтер и проверка типов

```bash
uv run ruff check app tests
uv run mypy app tests
uv run pytest
```

Тесты используют `pytest` + `fastapi.testclient.TestClient` и изолированную тестовую SQLite-БД (`aiosqlite`), покрывая `GET /info`, `GET /health`, `POST /forward` (201 и 422), `POST /token` (200 и 401), `GET /history` / `GET /history/{id}` (фильтрация, пагинация, 404), `DELETE /history` (401/403/200) и `GET /stats`.

## Структура проекта
```text
app/  
  main.py                 # сборка FastAPI-приложения, lifespan (seed)  
  config.py               # конфигурация сервиса из переменных окружения
  db/  
    engine.py             # async engine, Session, get_session  
    models.py             # Base, User, Prediction  
  auth/  
    security.py           # pwd, make_token, get_current_user, require_admin  
  schemas/  
    prediction.py         # PredictionRequest (валидатор 159 признаков), PredictionResponse  
    info.py               # InfoResponse  
    history.py            # HistoryItem, HistoryItemDetail, HistoryPage  
    user.py               # TokenResponse  
    stats.py              # LatencyStats, StatsResponse
  routers/  
    info.py               # GET /info  
    forward.py            # POST /forward  
    history.py            # GET /history, GET /history/{id}, DELETE /history  
    auth.py               # POST /token  
    health.py             # GET /health
    stats.py              # GET /stats
  services/  
    features.py           # загрузка feature_names.json  
    ml.py                 # загрузка модели, predict, get_model_info  
    predictions.py        # save_prediction, get_history, get_prediction, delete_history  
    seed.py               # создание admin/user  
    stats.py              # расчет статистики вызовов инференса и квантилей времени ответа
artifacts/  
  knn_pipeline.joblib     # обученный пайплайн (QuantileTransformer + KNN)  
  feature_names.json      # список 159 признаков  
  model_meta.json         # model_name, model_version, threshold  
examples/                 # примеры транзакций (json) для инференса модели
migrations/               # Alembic-миграции  
scripts/  
  train_and_save.py       # однократное обучение и сохранение артефактов  
  make_examples.py        # генерация examples/*.json из датасета  
tests/                    # тесты
Dockerfile  
docker-compose.yml  
requirements.txt  
alembic.ini  
.env.example  
```