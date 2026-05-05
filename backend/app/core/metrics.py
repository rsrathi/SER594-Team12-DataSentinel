"""
In-memory request metrics store.

Tracks latency (p50/p95) and error rate for the rolling last 1 000 requests.
Reset on process restart.
"""
import statistics
import threading
from collections import deque

_lock = threading.Lock()
_request_log: deque[dict] = deque(maxlen=1000)


def record_request(path: str, method: str, status_code: int, duration_ms: float) -> None:
    with _lock:
        _request_log.append(
            {
                "path": path,
                "method": method,
                "status_code": status_code,
                "duration_ms": duration_ms,
            }
        )


def get_metrics() -> dict:
    with _lock:
        entries = list(_request_log)

    if not entries:
        return {
            "total_requests": 0,
            "error_rate": 0.0,
            "error_count": 0,
            "latency_ms": {"p50": 0.0, "p95": 0.0, "min": 0.0, "max": 0.0},
        }

    durations = sorted(e["duration_ms"] for e in entries)
    n = len(durations)
    error_count = sum(1 for e in entries if e["status_code"] >= 400)
    p50 = statistics.median(durations)
    p95 = durations[min(int(0.95 * n), n - 1)]

    return {
        "total_requests": n,
        "error_rate": round(error_count / n, 4),
        "error_count": error_count,
        "latency_ms": {
            "p50": round(p50, 2),
            "p95": round(p95, 2),
            "min": round(durations[0], 2),
            "max": round(durations[-1], 2),
        },
    }
