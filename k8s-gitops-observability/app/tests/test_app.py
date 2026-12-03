import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import main  # noqa: E402

client = main.app.test_client()


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_home_has_version():
    data = client.get("/").get_json()
    assert "version" in data and "message" in data


def test_error_endpoint_returns_500():
    assert client.get("/error").status_code == 500


def test_slow_endpoint(monkeypatch):
    monkeypatch.setattr(main.time, "sleep", lambda s: None)  # keep tests fast
    assert client.get("/slow").status_code == 200


def test_metrics_are_exposed_and_recorded():
    client.get("/health")
    body = client.get("/metrics").get_data(as_text=True)
    assert "http_requests_total" in body
    assert 'endpoint="/health"' in body
    assert "http_request_duration_seconds_bucket" in body
