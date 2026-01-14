"""
Prometheus-style metrics module.
"""
from collections import defaultdict
from threading import Lock
from typing import Dict, List, Tuple


class MetricsCollector:
    def __init__(self):
        self._lock = Lock()
        self._http_requests: Dict[Tuple[str, int], int] = defaultdict(int)
        self._webhook_requests: Dict[str, int] = defaultdict(int)
        self._latency_buckets = [10, 50, 100, 250, 500, 1000]
        self._latency_counts: Dict[Tuple[str, float], int] = defaultdict(int)
        self._latency_sum: Dict[str, float] = defaultdict(float)
        self._latency_count: Dict[str, int] = defaultdict(int)

    def inc_http_requests(self, path: str, status: int):
        with self._lock:
            self._http_requests[(path, status)] += 1

    def inc_webhook_requests(self, result: str):
        with self._lock:
            self._webhook_requests[result] += 1

    def observe_latency(self, path: str, latency_ms: float):
        with self._lock:
            self._latency_sum[path] += latency_ms
            self._latency_count[path] += 1
            for bucket in self._latency_buckets:
                if latency_ms <= bucket:
                    self._latency_counts[(path, bucket)] += 1
            self._latency_counts[(path, float('inf'))] += 1

    def format_metrics(self) -> str:
        lines: List[str] = []
        with self._lock:
            lines.append("# HELP http_requests_total Total HTTP requests")
            lines.append("# TYPE http_requests_total counter")
            for (path, status), count in sorted(self._http_requests.items()):
                lines.append(f'http_requests_total{{path="{path}",status="{status}"}} {count}')
            lines.append("")
            lines.append("# HELP webhook_requests_total Webhook processing outcomes")
            lines.append("# TYPE webhook_requests_total counter")
            for result, count in sorted(self._webhook_requests.items()):
                lines.append(f'webhook_requests_total{{result="{result}"}} {count}')
            lines.append("")
            lines.append("# HELP request_latency_ms Request latency in milliseconds")
            lines.append("# TYPE request_latency_ms histogram")
            paths = set(path for path, _ in self._latency_counts.keys())
            for path in sorted(paths):
                for bucket in self._latency_buckets:
                    count = self._latency_counts.get((path, bucket), 0)
                    lines.append(f'request_latency_ms_bucket{{path="{path}",le="{bucket}"}} {count}')
                inf_count = self._latency_counts.get((path, float('inf')), 0)
                lines.append(f'request_latency_ms_bucket{{path="{path}",le="+Inf"}} {inf_count}')
                lines.append(f'request_latency_ms_sum{{path="{path}"}} {self._latency_sum.get(path, 0):.2f}')
                lines.append(f'request_latency_ms_count{{path="{path}"}} {self._latency_count.get(path, 0)}')
        return "\n".join(lines) + "\n"


metrics = MetricsCollector()

def get_metrics() -> MetricsCollector:
    return metrics
