"""Small Flask API that exposes Prometheus metrics, used to demo GitOps + monitoring on Kubernetes."""
import os
import random
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)

# Counter: only goes up. Rate of this = requests per second.
REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"]
)
# Histogram: counts requests into time buckets, so we can calculate p95 latency.
LATENCY = Histogram(
    "http_request_duration_seconds", "Request latency in seconds", ["endpoint"]
)


@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def record_metrics(response):
    if request.path != "/metrics":
        # Use the route pattern (not the raw URL) so labels stay low-cardinality
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        REQUESTS.labels(request.method, endpoint, str(response.status_code)).inc()
        LATENCY.labels(endpoint).observe(time.perf_counter() - g.start)
    return response


@app.get("/")
def home():
    return jsonify(
        message="Hello from the GitOps + Observability demo!",
        version=os.getenv("APP_VERSION", "dev"),
        pod=os.getenv("HOSTNAME", "local"),
    )


@app.get("/health")
def health():
    return jsonify(status="ok"), 200


@app.get("/slow")
def slow():
    # Simulates a slow request so latency graphs have something to show
    time.sleep(random.uniform(0.2, 1.2))
    return jsonify(status="slow but ok")


@app.get("/error")
def error():
    # Simulates a failing request so the error-rate alert can be demonstrated
    return jsonify(error="simulated failure"), 500


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
