FROM python:3.14-slim
WORKDIR /app
COPY requirements-lock.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements-lock.txt
COPY backend ./backend
COPY pipelines ./pipelines
COPY infra ./infra
COPY docs/policies ./docs/policies
RUN useradd --create-home app
USER app
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
