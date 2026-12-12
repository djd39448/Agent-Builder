"""Minimal Prometheus HTTP API client (stdlib only). Read-only: /api/v1/query and /api/v1/query_range."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


class PromError(RuntimeError):
    pass


def _get(base_url: str, path: str, params: dict, timeout: float = 30.0) -> dict:
    url = base_url.rstrip("/") + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    token = os.environ.get("PROM_BEARER_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:  # Prometheus returns JSON errors with 400/422
        try:
            body = json.loads(exc.read().decode("utf-8"))
        except Exception:
            raise PromError(f"HTTP {exc.code} from {url}") from exc
    except urllib.error.URLError as exc:
        raise PromError(f"cannot reach Prometheus at {base_url}: {exc.reason}") from exc
    if body.get("status") != "success":
        raise PromError(f"{body.get('errorType', 'error')}: {body.get('error', 'unknown error')}")
    return body["data"]


def query_scalar(base_url: str, expr: str, at: float | None = None) -> float | None:
    """Run an instant query and return the single value (sum of all series if several), or None if empty."""
    params = {"query": expr}
    if at is not None:
        params["time"] = f"{at:.3f}"
    data = _get(base_url, "/api/v1/query", params)
    rtype, result = data.get("resultType"), data.get("result", [])
    if rtype == "scalar":
        return float(result[1])
    if not result:
        return None
    return sum(float(series["value"][1]) for series in result)


def query_range(base_url: str, expr: str, start: float, end: float, step: str) -> list[tuple[float, float]]:
    """Run a range query and return [(ts, value)] for the first series (summed if several share timestamps)."""
    data = _get(base_url, "/api/v1/query_range", {"query": expr, "start": f"{start:.3f}", "end": f"{end:.3f}", "step": step})
    points: dict[float, float] = {}
    for series in data.get("result", []):
        for ts, val in series.get("values", []):
            v = float(val)
            if v != v:  # NaN
                continue
            points[float(ts)] = points.get(float(ts), 0.0) + v
    return sorted(points.items())


def now() -> float:
    return time.time()
