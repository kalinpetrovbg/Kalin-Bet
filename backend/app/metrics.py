from prometheus_client import Counter, Histogram

REQ_COUNT = Counter(
    "requests_total", "Total HTTP requests", ["route", "method", "status"]
)
LATENCY = Histogram("request_latency_seconds", "Request latency", ["route", "method"])
