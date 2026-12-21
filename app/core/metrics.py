"""Tiny Prometheus text-format registry (avoids a new dependency)."""
import threading

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)


def _esc(v: str) -> str:
    return v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._requests: dict[tuple[str, str, str], int] = {}
            self._hist: dict[tuple[str, str], list[float]] = {}  # [*bucket counts, sum, count]

    def observe(self, method: str, route: str, status: int, seconds: float) -> None:
        with self._lock:
            k = (method, route, str(status))
            self._requests[k] = self._requests.get(k, 0) + 1
            h = self._hist.setdefault((method, route), [0.0] * (len(_BUCKETS) + 2))
            for i, b in enumerate(_BUCKETS):
                if seconds <= b:
                    h[i] += 1
            h[-2] += seconds
            h[-1] += 1

    def render(self) -> str:
        out = [
            "# HELP http_requests_total Total HTTP requests.",
            "# TYPE http_requests_total counter",
        ]
        with self._lock:
            for (m, r, s), n in sorted(self._requests.items()):
                out.append(f'http_requests_total{{method="{m}",route="{_esc(r)}",status="{s}"}} {n}')
            out += [
                "# HELP http_request_duration_seconds HTTP request latency.",
                "# TYPE http_request_duration_seconds histogram",
            ]
            for (m, r), h in sorted(self._hist.items()):
                lbl = f'method="{m}",route="{_esc(r)}"'
                for i, b in enumerate(_BUCKETS):
                    out.append(f'http_request_duration_seconds_bucket{{{lbl},le="{b}"}} {int(h[i])}')
                out.append(f'http_request_duration_seconds_bucket{{{lbl},le="+Inf"}} {int(h[-1])}')
                out.append(f"http_request_duration_seconds_sum{{{lbl}}} {h[-2]:.6f}")
                out.append(f"http_request_duration_seconds_count{{{lbl}}} {int(h[-1])}")
        return "\n".join(out) + "\n"


metrics = Metrics()
router = APIRouter()


@router.get("/metrics", include_in_schema=False)
def metrics_endpoint() -> PlainTextResponse:
    # ASSUMPTION: /metrics is restricted at the reverse proxy (Nginx/Traefik), not in-app.
    return PlainTextResponse(metrics.render(), media_type="text/plain; version=0.0.4")
