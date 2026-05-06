from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from threading import Lock


@dataclass
class MetricsStore:
    requests_total: Counter = field(default_factory=Counter)
    status_total: Counter = field(default_factory=Counter)
    endpoint_latency_ms: dict[str, float] = field(default_factory=dict)
    _lock: Lock = field(default_factory=Lock)

    def record(self, path: str, status_code: int, latency_ms: float) -> None:
        with self._lock:
            self.requests_total[path] += 1
            self.status_total[str(status_code)] += 1
            current = self.endpoint_latency_ms.get(path)
            if current is None:
                self.endpoint_latency_ms[path] = latency_ms
            else:
                self.endpoint_latency_ms[path] = round((current + latency_ms) / 2, 2)

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "requests_total": dict(self.requests_total),
                "status_total": dict(self.status_total),
                "endpoint_latency_ms": self.endpoint_latency_ms.copy(),
            }


metrics_store = MetricsStore()
