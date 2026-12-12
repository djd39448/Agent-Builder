"""Capacity forecasting: least-squares linear trend and time until a threshold is crossed."""
from __future__ import annotations

import csv
from datetime import datetime, timezone

from . import durations, prom


def _ts(text: str) -> float:
    text = str(text).strip()
    try:
        return float(text)
    except ValueError:
        t = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def load_csv(path: str) -> list[tuple[float, float]]:
    """CSV with columns timestamp,value (header optional). Timestamps: unix seconds or ISO 8601."""
    pts = []
    with open(path, newline="", encoding="utf-8") as fh:
        for i, row in enumerate(csv.reader(fh)):
            if not row or row[0].startswith("#"):
                continue
            try:
                pts.append((_ts(row[0]), float(row[1])))
            except (ValueError, IndexError):
                if i == 0:
                    continue  # header
                raise ValueError(f"{path}:{i + 1}: expected timestamp,value") from None
    return sorted(pts)


def from_prometheus(prom_url: str, query: str, days: float, step: str, end: float | None = None) -> list[tuple[float, float]]:
    end = end if end is not None else prom.now()
    return prom.query_range(prom_url, query, end - days * 86400, end, step)


def forecast(points: list[tuple[float, float]], threshold: float | None = None, horizon_days: float = 90) -> dict:
    pts = [(float(t), float(v)) for t, v in points]
    if len(pts) < 3:
        raise ValueError("need at least 3 points to fit a trend")
    n = len(pts)
    xs = [(t - pts[0][0]) / 86400 for t, _ in pts]  # days since first point
    ys = [v for _, v in pts]
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError("all points have the same timestamp")
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    intercept = my - slope * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    r2 = 1 - ss_res / ss_tot if ss_tot else 1.0
    x_last = xs[-1]
    fitted_now = intercept + slope * x_last
    res = {
        "points": n,
        "span_days": round(x_last, 3),
        "first": datetime.fromtimestamp(pts[0][0], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "last": datetime.fromtimestamp(pts[-1][0], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "current_value": ys[-1],
        "peak_value": max(ys),
        "trend_per_day": slope,
        "trend_per_30d": slope * 30,
        "fitted_now": fitted_now,
        "r_squared": round(r2, 4),
        f"forecast_in_{int(horizon_days)}d": intercept + slope * (x_last + horizon_days),
        "confidence": "low" if r2 < 0.5 or n < 10 else ("medium" if r2 < 0.8 else "high"),
    }
    if threshold is not None:
        res["threshold"] = threshold
        res["headroom_now"] = round(1 - max(ys[-1], fitted_now) / threshold, 4) if threshold else None
        if max(ys[-1], fitted_now) >= threshold:
            res["days_to_threshold"] = 0
            res["status"] = "over_threshold"
        elif slope <= 0:
            res["days_to_threshold"] = None
            res["status"] = "not_growing"
        else:
            days = (threshold - fitted_now) / slope
            res["days_to_threshold"] = round(days, 1)
            res["threshold_date"] = datetime.fromtimestamp(pts[-1][0] + days * 86400, timezone.utc).strftime("%Y-%m-%d")
            res["status"] = "act_now" if days <= 30 else ("plan" if days <= horizon_days else "ok")
    return res


def parse_step(step: str) -> str:
    durations.parse(step)
    return step
