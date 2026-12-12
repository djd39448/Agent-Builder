"""Prometheus-style duration strings <-> seconds."""
from __future__ import annotations

import re

_UNITS = {"ms": 0.001, "s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800, "y": 31536000}
_RE = re.compile(r"(\d+)(ms|s|m|h|d|w|y)")


def parse(text: str) -> float:
    text = str(text).strip()
    parts = _RE.findall(text)
    if not parts or "".join(n + u for n, u in parts) != text:
        raise ValueError(f"invalid duration {text!r}; use e.g. 30d, 6h, 5m, 1h30m")
    return sum(int(n) * _UNITS[u] for n, u in parts)


def fmt(seconds: float) -> str:
    seconds = int(round(seconds))
    if seconds <= 0:
        return "0s"
    out = []
    for unit in ("d", "h", "m", "s"):
        size = _UNITS[unit]
        if seconds >= size:
            n, seconds = divmod(seconds, size)
            out.append(f"{int(n)}{unit}")
    return "".join(out)
