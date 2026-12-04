"""Stay price estimator: gradient-boosted quantile regression of the nightly rate.

The model learns how a booking's nightly rate (ADR) depends on the hotel, room type, month,
weekday, lead time, length of stay and party size. Three models predict the 10th, 50th and
90th percentile of the rate, so every quote comes with a likely range, not just a number.

Accuracy is measured honestly: the model is trained on earlier check-ins and scored on the
most recent 20%, which it never saw, against a simple baseline (the hotel-and-room median).
The served model is then refitted on all bookings so quotes use the latest prices.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance

from .data import ROOM_TYPES
from .models import ROOM_CAPACITY

FEATURES = ["hotelCode", "roomTypeCode", "checkInMonth", "checkInWeekday", "leadTime", "nights", "guests"]
FEATURE_LABELS = {"hotelCode": "hotel", "roomTypeCode": "room type", "checkInMonth": "month",
                  "checkInWeekday": "weekday", "leadTime": "lead time", "nights": "length of stay",
                  "guests": "guests"}
QUANTILES = (0.1, 0.5, 0.9)
MIN_BOOKINGS = 500
MAX_LEAD_DAYS = 365
MODEL_NAME = "Gradient-boosted quantile regression (10th / 50th / 90th percentile nightly rate)"


def _features(frame: pd.DataFrame, hotels: list[str]) -> np.ndarray:
    codes = {h: i for i, h in enumerate(hotels)}
    out = pd.DataFrame({
        "hotelCode": frame["hotelName"].astype(str).map(codes),
        "roomTypeCode": frame["roomTypeCode"],
        "checkInMonth": frame["checkInMonth"],
        "checkInWeekday": frame["checkInWeekday"],
        "leadTime": frame["leadTime"],
        "nights": frame["nights"],
        "guests": frame["guests"],
    })
    return out[FEATURES].to_numpy(dtype=float)


def _fit(X: np.ndarray, y: np.ndarray, quantile: float, seed: int) -> HistGradientBoostingRegressor:
    # Hotel and room type are categorical (columns 0 and 1); the rest are ordered numbers.
    # Small trees with early stopping: quantile loss refits every leaf each round, so this keeps
    # training to a few seconds with the same holdout accuracy as larger models.
    return HistGradientBoostingRegressor(
        loss="quantile", quantile=quantile, max_iter=100, learning_rate=0.15, max_leaf_nodes=15,
        min_samples_leaf=40, early_stopping=True, categorical_features=[0, 1], random_state=seed,
    ).fit(X, y)


def _mape(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.mean(np.abs(predicted - actual) / actual) * 100)


@dataclass
class RateModel:
    hotels: list[str]
    room_types: list[str]
    models: dict[float, HistGradientBoostingRegressor]
    typical_rates: dict[tuple[str, str], float]
    metrics: dict
    importance: list[dict]

    def summary(self) -> dict:
        return {
            "model": MODEL_NAME,
            "metrics": self.metrics,
            "featureImportance": self.importance,
            "hotels": self.hotels,
            "roomTypes": self.room_types,
            "roomCapacity": {rt: ROOM_CAPACITY.get(rt, 6) for rt in self.room_types},
        }

    def quote(self, hotel_name: str, room_type: str, check_in: date, nights: int, guests: int,
              today: date | None = None) -> dict:
        """Predict the nightly rate and an 80% range for one stay. Raises ValueError on bad input."""
        today = today or date.today()
        if hotel_name not in self.hotels:
            raise ValueError(f"Unknown hotel '{hotel_name}'. Known hotels: {', '.join(self.hotels)}.")
        if room_type not in self.room_types:
            raise ValueError(f"Unknown room type '{room_type}'. Known room types: {', '.join(self.room_types)}.")
        capacity = ROOM_CAPACITY.get(room_type, 6)
        if not 1 <= guests <= capacity:
            raise ValueError(f"A {room_type.lower()} room holds 1 to {capacity} guests.")
        if not 1 <= nights <= 30:
            raise ValueError("Nights must be between 1 and 30.")
        lead = (check_in - today).days
        if not 0 <= lead <= MAX_LEAD_DAYS:
            raise ValueError(f"Check-in date must be between today and {MAX_LEAD_DAYS} days from now.")

        row = pd.DataFrame([{
            "hotelName": hotel_name, "roomTypeCode": ROOM_TYPES.index(room_type),
            "checkInMonth": check_in.month, "checkInWeekday": check_in.weekday(),
            "leadTime": lead, "nights": nights, "guests": guests,
        }])
        X = _features(row, self.hotels)
        # Separately trained quantile models can cross; sorting keeps low <= median <= high.
        low, mid, high = sorted(float(np.exp(self.models[q].predict(X)[0])) for q in QUANTILES)
        typical = self.typical_rates.get((hotel_name, room_type))
        nightly = round(mid, -1)
        return {
            "hotelName": hotel_name,
            "roomType": room_type,
            "checkInDate": check_in.isoformat(),
            "nights": nights,
            "guests": guests,
            "leadTimeDays": lead,
            "nightlyRate": nightly,
            "low": round(low, -1),
            "high": round(high, -1),
            "totalStay": nightly * nights,  # from the shown nightly rate, so the numbers add up on screen
            "typicalNightlyRate": round(typical, -1) if typical else None,
            "vsTypicalPct": round((mid - typical) / typical * 100, 1) if typical else None,
        }


def train_rate_model(df: pd.DataFrame, today: pd.Timestamp | None = None, seed: int = 13) -> RateModel:
    """Train, evaluate on a time-based holdout, then refit on everything for serving."""
    today = (today or pd.Timestamp.today()).normalize()
    live = df[(df["isCancelled"] == 0) & (df["adr"] > 0)].sort_values("checkInDate", kind="stable")
    if len(live) < MIN_BOOKINGS:
        raise ValueError(f"Need at least {MIN_BOOKINGS} non-cancelled bookings to train the rate model.")

    hotels = sorted(live["hotelName"].astype(str).unique())
    present = set(live["roomType"].astype(str))
    room_types = [rt for rt in ROOM_TYPES if rt in present]
    X = _features(live, hotels)
    y = np.log(live["adr"].to_numpy(dtype=float))  # quantiles survive the log transform

    # Time-based holdout: learn from earlier check-ins, score on the latest 20%.
    split = int(len(live) * 0.8)
    X_tr, X_te, y_tr, y_te = X[:split], X[split:], y[:split], y[split:]
    holdout = {q: _fit(X_tr, y_tr, q, seed) for q in QUANTILES}
    actual = np.exp(y_te)
    lo, mid, hi = (np.exp(holdout[q].predict(X_te)) for q in QUANTILES)

    train_part, test_part = live.iloc[:split], live.iloc[split:]
    pair_median = train_part.groupby(["hotelName", "roomType"])["adr"].median()
    keys = pd.MultiIndex.from_arrays([test_part["hotelName"], test_part["roomType"]])
    baseline = pair_median.reindex(keys).fillna(train_part["adr"].median()).to_numpy(dtype=float)

    sample = np.random.default_rng(seed).choice(len(X_te), size=min(3000, len(X_te)), replace=False)
    perm = permutation_importance(holdout[0.5], X_te[sample], y_te[sample], scoring="neg_mean_absolute_error",
                                  n_repeats=3, random_state=seed)
    gains = np.clip(perm.importances_mean, 0, None)
    total = gains.sum() or 1.0
    importance = sorted(({"feature": FEATURE_LABELS[f], "importance": round(float(g / total), 3)}
                         for f, g in zip(FEATURES, gains)), key=lambda d: -d["importance"])

    metrics = {
        "holdoutMAPE": round(_mape(actual, mid), 2),
        "baselineMAPE": round(_mape(actual, baseline), 2),
        "holdoutMAE": round(float(np.mean(np.abs(mid - actual))), 2),
        "intervalCoveragePct": round(float(np.mean((actual >= lo) & (actual <= hi)) * 100), 1),
        "trainSize": int(split),
        "testSize": int(len(X_te)),
        "testPeriod": f"{test_part['checkInDate'].min().date().isoformat()} to "
                      f"{test_part['checkInDate'].max().date().isoformat()}",
    }

    # "Typical" rate for comparison: recent median per hotel and room, else the all-time median.
    recent = live[(live["checkInDate"] >= today - timedelta(days=90)) & (live["checkInDate"] < today)]
    typical = live.groupby(["hotelName", "roomType"])["adr"].median().to_dict()
    typical.update(recent.groupby(["hotelName", "roomType"])["adr"].median().to_dict())

    serving = {q: _fit(X, y, q, seed) for q in QUANTILES}
    return RateModel(hotels=hotels, room_types=room_types, models=serving,
                     typical_rates={(str(h), str(r)): float(v) for (h, r), v in typical.items()},
                     metrics=metrics, importance=importance)
