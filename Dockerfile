FROM python:3.10-slim

WORKDIR /app

# системный пользователь без права логина — для запуска от непривилегированного
RUN useradd --create-home --shell /usr/sbin/nologin appuser

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# копируем только то, что нужно сервису
COPY app ./app
COPY artifacts ./artifacts
COPY examples ./examples
COPY migrations ./migrations
COPY alembic.ini .

USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]