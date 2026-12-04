import os
from datetime import date, timedelta

os.environ["DATA_SOURCE"] = "demo"

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app import assistant, models, rate_model, segments
from app.data import daily_series, prepare
from app.demo_data import generate_bookings
from app.main import app


@pytest.fixture(scope="module")
def df():
    return prepare(generate_bookings(days=500, seed=3))


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def test_prepare_derives_features(df):
    assert {"nights", "adr", "leadTime", "isCancelled"} <= set(df.columns)
    assert (df["nights"] >= 1).all()
    row = df.iloc[0]
    assert row["adr"] == pytest.approx(row["totalRevenue"] / row["nights"])


def test_daily_series_excludes_cancelled_and_spreads_nights():
    raw = pd.DataFrame([
        {"id": 1, "hotelName": "H", "guestName": "A", "checkInDate": "2026-01-01", "checkOutDate": "2026-01-03",
         "guests": 1, "roomType": "DOUBLE", "bookingStatus": "CHECKED_OUT", "totalRevenue": 200.0,
         "createdAt": "2025-12-01T10:00:00"},
        {"id": 2, "hotelName": "H", "guestName": "B", "checkInDate": "2026-01-01", "checkOutDate": "2026-01-02",
         "guests": 1, "roomType": "DOUBLE", "bookingStatus": "CANCELLED", "totalRevenue": 999.0,
         "createdAt": "2025-12-01T10:00:00"},
    ])
    s = daily_series(prepare(raw))
    assert list(s["revenue"]) == [100.0, 100.0]
    assert list(s["roomsSold"]) == [1, 1]


def test_forecast_beats_or_matches_seasonal_naive(df):
    f = models.forecast_revenue(df, horizon=30)
    assert len(f["points"]) == 30
    assert all(p["lower"] <= p["forecastRevenue"] <= p["upper"] for p in f["points"])
    assert f["backtest"]["modelMAPE"] <= f["backtest"]["seasonalNaiveMAPE"] * 1.15


def test_forecast_reports_short_history_clearly():
    young = prepare(generate_bookings(days=40, seed=4))
    with pytest.raises(ValueError, match="8 weeks"):
        models.forecast_revenue(young, today=young["checkInDate"].min() + pd.Timedelta(days=5))


def test_live_data_without_enough_history_falls_back_to_demo(monkeypatch):
    from app import data as data_mod

    recent = pd.DataFrame([{
        "id": i, "hotelName": "H", "guestName": "G", "checkInDate": f"2026-11-{1 + i % 10:02d}",
        "checkOutDate": f"2026-11-{2 + i % 10:02d}", "guests": 2, "roomType": "DOUBLE",
        "bookingStatus": "CONFIRMED", "totalRevenue": 4000.0, "createdAt": "2026-10-30T10:00:00",
    } for i in range(400)])
    monkeypatch.setattr(data_mod, "DATA_SOURCE", "auto")
    monkeypatch.setattr(data_mod, "fetch_from_api", lambda timeout=5.0: recent)
    ds = data_mod.load_dataset()
    assert ds.source == "demo"
    assert "spanning 56+ days" in ds.note


def test_forecast_needs_history():
    tiny = prepare(generate_bookings(days=30, seed=1))
    with pytest.raises(ValueError):
        models.forecast_revenue(tiny, today=tiny["checkInDate"].max())


def test_anomalies_find_injected_errors(df):
    a = models.detect_anomalies(df, top=10)
    reasons = " ".join(i["reason"] for i in a["items"])
    assert "exceeds the single room capacity" in reasons
    assert "Nightly rate" in reasons


def test_cancellation_model_learns_signal(df):
    r = models.cancellation_risk(df)
    assert r["metrics"]["rocAuc"] > 0.6
    assert r["featureImportance"][0]["feature"] == "leadTime"
    risks = [i["cancellationRisk"] for i in r["items"]]
    assert risks == sorted(risks, reverse=True)


def test_rate_recommendations_are_clamped(df):
    f = models.forecast_revenue(df)
    p = models.rate_recommendations(df, f)
    for day in p["days"]:
        for room, rate in day["rates"].items():
            assert 0.8 * p["baseAdr"][room] <= rate <= 1.3 * p["baseAdr"][room]


@pytest.mark.parametrize("question,expected", [
    ("What is the revenue forecast for next month?", "forecast"),
    ("Which bookings are likely to cancel?", "cancellation rate"),
    ("Show me anomalies", "flagged"),
    ("Which hotel is the best?", "leads the last 90 days"),
])
def test_rule_assistant_routes_intents(df, question, expected):
    f = models.forecast_revenue(df)
    ctx = assistant.build_context(df, f, models.detect_anomalies(df), models.cancellation_risk(df))
    out = assistant.answer(question, ctx)
    assert out["engine"] == "rules"
    assert expected in out["answer"]


def test_api_endpoints(client):
    assert client.get("/health").json() == {"status": "UP"}
    ov = client.get("/api/ai/overview").json()
    assert ov["meta"]["dataSource"] == "demo"
    assert len(client.get("/api/ai/forecast?days=14").json()["points"]) == 14
    assert client.get("/api/ai/anomalies?limit=5").status_code == 200
    assert client.get("/api/ai/cancellation-risk").status_code == 200
    assert len(client.get("/api/ai/pricing").json()["days"]) == 14
    ans = client.post("/api/ai/ask", json={"question": "forecast next month"}).json()
    assert "forecast" in ans["answer"].lower()


def test_segments_partition_all_bookings(df):
    s = segments.guest_segments(df)
    assert 3 <= s["clusters"] <= 6
    assert sum(x["bookings"] for x in s["segments"]) == len(df)
    assert sum(x["revenueSharePct"] for x in s["segments"]) == pytest.approx(100, abs=0.5)
    names = [x["name"] for x in s["segments"]]
    assert len(names) == len(set(names))
    assert -1 <= s["silhouette"] <= 1


def test_segments_are_reproducible(df):
    assert segments.guest_segments(df) == segments.guest_segments(df)


def test_segments_need_enough_bookings(df):
    s = segments.guest_segments(df.head(20))
    assert s["segments"] == []
    assert "at least" in s["note"]


def test_segments_endpoint_and_assistant(client):
    body = client.get("/api/ai/segments").json()
    assert body["segments"] and body["meta"]["dataSource"] == "demo"
    ans = client.post("/api/ai/ask", json={"question": "What guest segments do we have?"}).json()
    assert body["segments"][0]["name"] in ans["answer"]


@pytest.fixture(scope="module")
def rates(df):
    return rate_model.train_rate_model(df)


def test_rate_model_beats_baseline_with_calibrated_range(rates):
    s = rates.summary()
    assert s["metrics"]["holdoutMAPE"] < s["metrics"]["baselineMAPE"]
    assert 65 <= s["metrics"]["intervalCoveragePct"] <= 95
    assert s["featureImportance"][0]["feature"] in {"room type", "hotel"}


def _tuesday_and_saturday_same_month(today):
    eighth = (today.replace(day=1) + timedelta(days=32)).replace(day=8)  # the 8th of next month
    tuesday = eighth + timedelta(days=(1 - eighth.weekday()) % 7)        # falls on the 8th-14th
    return tuesday, tuesday + timedelta(days=4)                          # Saturday, 12th-18th


def test_rate_quote_is_ordered_and_prices_weekends_higher(rates):
    today = date.today()
    tuesday, saturday = _tuesday_and_saturday_same_month(today)
    weekday = rates.quote(rates.hotels[0], "DOUBLE", tuesday, 2, 2, today=today)
    weekend = rates.quote(rates.hotels[0], "DOUBLE", saturday, 2, 2, today=today)
    assert weekday["low"] <= weekday["nightlyRate"] <= weekday["high"]
    assert weekend["nightlyRate"] > weekday["nightlyRate"]
    assert weekend["totalStay"] == weekend["nightlyRate"] * 2


def test_rate_quote_validates_input(rates):
    today = date.today()
    soon = today + timedelta(days=10)
    with pytest.raises(ValueError, match="Unknown hotel"):
        rates.quote("Nowhere Inn", "DOUBLE", soon, 2, 2, today=today)
    with pytest.raises(ValueError, match="1 to 2 guests"):
        rates.quote(rates.hotels[0], "SINGLE", soon, 2, 5, today=today)
    with pytest.raises(ValueError, match="between today"):
        rates.quote(rates.hotels[0], "DOUBLE", today - timedelta(days=1), 2, 2, today=today)


def test_rate_model_needs_enough_bookings(df):
    with pytest.raises(ValueError, match="at least"):
        rate_model.train_rate_model(df.head(50))


def test_rate_endpoints(client):
    summary = client.get("/api/ai/rate-model").json()
    assert summary["hotels"] and summary["metrics"]["holdoutMAPE"] > 0
    stay = {"hotelName": summary["hotels"][0], "roomType": "DELUXE",
            "checkInDate": (date.today() + timedelta(days=21)).isoformat(), "nights": 3, "guests": 2}
    ok = client.post("/api/ai/rate-quote", json=stay)
    assert ok.status_code == 200 and ok.json()["nightlyRate"] > 0
    unknown = client.post("/api/ai/rate-quote", json={**stay, "hotelName": "Nowhere Inn"})
    assert unknown.status_code == 422 and "Known hotels" in unknown.json()["detail"]
    assert client.post("/api/ai/rate-quote", json={**stay, "nights": 0}).status_code == 422


def test_ask_validates_input(client):
    assert client.post("/api/ai/ask", json={"question": "?"}).status_code == 422
