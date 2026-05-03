FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY examples ./examples
COPY .env.example ./.env.example

# Output and run artifacts are persisted through compose-mounted volumes.
RUN mkdir -p /app/output /app/runs

CMD ["python", "-m", "src.content_studio.main", "--input-file", "examples/topic_input.json"]
