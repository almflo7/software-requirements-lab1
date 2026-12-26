FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LAB5_DB=/data/food.sqlite3

# Install only the HTTP service dependencies from local Linux wheels.
COPY requirements.txt ./
COPY wheels/ /wheels/
RUN python -m pip install --no-index --no-cache-dir --find-links=/wheels -r requirements.txt

RUN useradd --create-home appuser \
    && mkdir -p /data \
    && chown appuser:appuser /data

COPY app/ ./app/
USER appuser
EXPOSE 8080
CMD ["python", "-m", "app.main"]
