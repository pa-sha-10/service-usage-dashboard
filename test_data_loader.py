from datetime import date

from fastapi.testclient import TestClient
from pytest import approx

from app import app
from data_loader import QUALITY, ROWS, compare, metrics, summary


def test_cleaning_preserves_valid_metrics():
    assert QUALITY == {
        "input_rows": 241,
        "included": 239,
        "duplicates": 1,
        "conflicts": 1,
        "normalized_names": 1,
        "missing_latency": 2,
        "negative_cost": 1,
    }
    assert len({(r["date"], r["service"], r["region"]) for r in ROWS}) == 239
    assert sum(r["p95_ms"] is None for r in ROWS) == 2
    invalid = [r for r in ROWS if r["cost_usd"] is None]
    assert metrics(invalid)["requests"] == 273809
    assert metrics(invalid)["cost_usd"] is None


def test_weighted_degradation_requires_complete_weeks():
    end = date(2026, 10, 30)
    alert = summary(ROWS, end)["alert"]
    assert alert["service"] == "search"
    assert alert["week"]["change"] == approx(1.85457, abs=0.00001)
    assert compare([r for r in ROWS if r["service"] == "web-gateway"], end) is None


def test_filters_match_across_routes():
    client = TestClient(app)
    params = {
        "service": "search",
        "start_date": "2026-10-30",
        "end_date": "2026-10-30",
        "q": "SOUTH",
    }
    rows = client.get("/api/usage", params=params).json()
    result = client.get("/api/summary", params=params).json()
    assert len(rows) == 1
    assert result["services"][0]["region"] == rows[0]["region"] == "ap-southeast-1"
    assert result["requests"] == rows[0]["requests"] == 276439
    assert result["alert"] is None
    assert client.get("/api/usage?q=absent").json() == []
    assert (
        client.get("/api/usage?start_date=2026-10-25&end_date=2026-10-20").status_code
        == 422
    )
