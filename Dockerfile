FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml poetry.lock* ./

RUN pip install --no-cache-dir poetry \
    && poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi

COPY qa_helper-app ./qa_helper-app

# Set working directory to the application source root
WORKDIR /app/qa_helper-app/src

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
