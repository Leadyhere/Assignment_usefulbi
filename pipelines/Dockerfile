FROM python:3.14-slim
WORKDIR /app
COPY requirements-lock.txt ./
RUN pip install --no-cache-dir -r requirements-lock.txt
COPY backend ./backend
COPY pipelines ./pipelines
COPY infra ./infra
RUN useradd --create-home app && mkdir -p /app/data/bronze && chown -R app:app /app/data
USER app
CMD ["python", "-m", "pipelines.run_pipeline"]
