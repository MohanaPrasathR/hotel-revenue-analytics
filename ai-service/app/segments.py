"""Guest segmentation: K-Means clustering of bookings by how guests book and stay."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

SEGMENT_FEATURES = ["leadTime", "nights", "guests", "logAdr", "isWeekend"]
MIN_BOOKINGS = 100

_ACTIONS = {
    "long": "Offer weekly rates and laundry or dining bundles.",
    "early": "Use early-bird rates with a deposit to limit late cancellations.",
    "groups": "Package connecting rooms, extra beds and meal plans.",
    "weekend": "Sell two-night weekend packages and late check-out.",
    "weekday": "Pitch corporate rates, fast Wi-Fi and early breakfast.",
    "premium": "Promote suite upgrades and paid experiences before arrival.",
    "value": "Target with direct-booking offers and low-cost add-ons.",
    "late": "Keep mobile-friendly same-week deals on unsold rooms.",
    "core": "Protect this base with loyalty perks and consistent pricing.",
}


def _describe(centre: np.ndarray) -> tuple[str, str]:
    """Name one cluster from its centre, expressed in standard deviations from the average booking."""
    z = dict(zip(SEGMENT_FEATURES, centre))
    # A very long stay or very early booking defines a segment on its own.
    if z["nights"] >= 1:
        return "Long-stay guests", _ACTIONS["long"]
    if z["leadTime"] >= 1:
        return "Early planners", _ACTIONS["early"]

    day = "weekend" if z["isWeekend"] >= 0.5 else "weekday" if z["isWeekend"] <= -0.5 else None
    party = "groups and families" if z["guests"] >= 0.5 else "solo and couples" if z["guests"] <= -0.25 else None
    if day or party:
        name = " ".join(filter(None, [day, party or "guests"]))
        action = _ACTIONS["groups"] if z["guests"] >= 0.5 else _ACTIONS[day or "core"]
        return name[0].upper() + name[1:], action
    if z["logAdr"] >= 0.5:
        return "Premium spenders", _ACTIONS["premium"]
    if z["logAdr"] <= -0.5:
        return "Value seekers", _ACTIONS["value"]
    if z["leadTime"] <= -0.5:
        return "Last-minute bookers", _ACTIONS["late"]
    return "Core guests", _ACTIONS["core"]


def _name_segments(centres: np.ndarray) -> list[tuple[str, str]]:
    """Describe every cluster, numbering any repeated names so each stays distinct."""
    seen: dict[str, int] = {}
    result = []
    for centre in centres:
        name, action = _describe(centre)
        seen[name] = seen.get(name, 0) + 1
        result.append((name if seen[name] == 1 else f"{name} {seen[name]}", action))
    return result


def guest_segments(df: pd.DataFrame, k_range: tuple[int, ...] = (3, 4, 5, 6), seed: int = 5) -> dict:
    """Cluster bookings and describe each segment.

    The number of clusters is the one in `k_range` with the best silhouette score. Cancellation
    status is deliberately not a clustering feature, so each segment's cancellation rate is an
    independent observation about it.
    """
    model_name = "K-Means (k chosen by silhouette score)"
    if len(df) < MIN_BOOKINGS:
        return {"model": model_name, "segments": [], "note": f"Need at least {MIN_BOOKINGS} bookings"}

    data = df.copy()
    data["logAdr"] = np.log1p(data["adr"])
    data["isWeekend"] = (data["checkInWeekday"] >= 4).astype(int)
    X = StandardScaler().fit_transform(data[SEGMENT_FEATURES].to_numpy(dtype=float))

    best = None
    for k in k_range:
        km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X)
        if len(set(km.labels_)) < 2:
            continue
        score = silhouette_score(X, km.labels_, sample_size=min(3000, len(X)), random_state=seed)
        if best is None or score > best[0]:
            best = (score, km)
    if best is None:
        return {"model": model_name, "segments": [], "note": "Bookings are too similar to segment"}

    score, km = best
    data["cluster"] = km.labels_
    names = _name_segments(km.cluster_centers_)
    live_revenue = float(data.loc[data["isCancelled"] == 0, "totalRevenue"].sum()) or 1.0

    segments = []
    for cluster, (name, action) in enumerate(names):
        members = data[data["cluster"] == cluster]
        if members.empty:
            continue
        revenue = float(members.loc[members["isCancelled"] == 0, "totalRevenue"].sum())
        segments.append({
            "name": name,
            "bookings": int(len(members)),
            "sharePct": round(len(members) / len(data) * 100, 1),
            "revenue": round(revenue, 2),
            "revenueSharePct": round(revenue / live_revenue * 100, 1),
            "medianNightlyRate": round(float(members["adr"].median()), 2),
            "avgNights": round(float(members["nights"].mean()), 1),
            "avgLeadTimeDays": round(float(members["leadTime"].mean()), 1),
            "avgGuests": round(float(members["guests"].mean()), 1),
            "weekendSharePct": round(float(members["isWeekend"].mean()) * 100, 1),
            "cancellationRatePct": round(float(members["isCancelled"].mean()) * 100, 1),
            "action": action,
        })
    segments.sort(key=lambda s: -s["revenue"])
    return {"model": model_name, "clusters": len(segments), "silhouette": round(float(score), 3),
            "segments": segments}
