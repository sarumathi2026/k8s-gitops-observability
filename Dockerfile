FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ .

# Set by the pipeline to the Git commit SHA
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}

# Numeric user ID so Kubernetes can verify the container is not root
RUN useradd --uid 10001 --no-create-home appuser
USER 10001

EXPOSE 8000

# ONE worker with threads: Prometheus metrics live in the worker's memory,
# so several worker processes would each report different numbers.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "main:app"]
