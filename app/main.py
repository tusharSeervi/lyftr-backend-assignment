"""
FastAPI application - main entry point.
"""
import hashlib
import hmac
import time
from typing import Optional

from fastapi import FastAPI, Header, Query, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from .config import get_settings
from .logging_utils import generate_request_id, get_logger, log_request, request_id_var, setup_logging
from .metrics import get_metrics
from .models import ErrorResponse, HealthResponse, MessageItem, MessagesResponse, SenderCount, StatsResponse, WebhookPayload, WebhookResponse
from .storage import get_stats, get_messages, init_db, insert_message, is_db_ready

setup_logging()
logger = get_logger(__name__)
app = FastAPI(title="Lyftr AI Webhook API", version="1.0.0")


@app.on_event("startup")
async def startup_event():
    settings = get_settings()
    if not settings.is_configured():
        logger.warning("WEBHOOK_SECRET is not configured")
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")


@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    start_time = time.time()
    request_id = generate_request_id()
    request_id_var.set(request_id)
    response = await call_next(request)
    latency_ms = (time.time() - start_time) * 1000
    path = request.url.path
    metrics = get_metrics()
    metrics.inc_http_requests(path, response.status_code)
    metrics.observe_latency(path, latency_ms)
    if path not in ["/health/live", "/health/ready", "/metrics"]:
        log_request(logger, method=request.method, path=path, status=response.status_code, latency_ms=latency_ms)
    response.headers["X-Request-ID"] = request_id
    return response


def verify_signature(body: bytes, signature: str) -> bool:
    settings = get_settings()
    if not settings.webhook_secret:
        return False
    expected = hmac.new(settings.webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


@app.post("/webhook", response_model=WebhookResponse, responses={401: {"model": ErrorResponse}})
async def webhook(request: Request, x_signature: Optional[str] = Header(None, alias="X-Signature")):
    metrics = get_metrics()
    start_time = time.time()
    body = await request.body()
    if not x_signature or not verify_signature(body, x_signature):
        metrics.inc_webhook_requests("invalid_signature")
        latency_ms = (time.time() - start_time) * 1000
        log_request(logger, method="POST", path="/webhook", status=401, latency_ms=latency_ms, result="invalid_signature")
        logger.error("Invalid or missing signature")
        return JSONResponse(status_code=401, content={"detail": "invalid signature"})
    import json
    payload_dict = json.loads(body)
    payload = WebhookPayload(**payload_dict)
    is_new = insert_message(message_id=payload.message_id, from_msisdn=payload.from_, to_msisdn=payload.to, ts=payload.ts, text=payload.text)
    result = "created" if is_new else "duplicate"
    metrics.inc_webhook_requests(result)
    latency_ms = (time.time() - start_time) * 1000
    log_request(logger, method="POST", path="/webhook", status=200, latency_ms=latency_ms, message_id=payload.message_id, dup=not is_new, result=result)
    return WebhookResponse(status="ok")


@app.get("/messages", response_model=MessagesResponse)
async def list_messages(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), from_: Optional[str] = Query(None, alias="from"), since: Optional[str] = Query(None), q: Optional[str] = Query(None)):
    messages, total = get_messages(limit=limit, offset=offset, from_filter=from_, since=since, q=q)
    return MessagesResponse(data=[MessageItem(**msg) for msg in messages], total=total, limit=limit, offset=offset)


@app.get("/stats", response_model=StatsResponse)
async def stats():
    stats_data = get_stats()
    return StatsResponse(total_messages=stats_data["total_messages"], senders_count=stats_data["senders_count"], messages_per_sender=[SenderCount(**s) for s in stats_data["messages_per_sender"]], first_message_ts=stats_data["first_message_ts"], last_message_ts=stats_data["last_message_ts"])


@app.get("/health/live", response_model=HealthResponse)
async def health_live():
    return HealthResponse(status="ok")


@app.get("/health/ready", response_model=HealthResponse)
async def health_ready():
    settings = get_settings()
    if not settings.is_configured():
        return JSONResponse(status_code=503, content={"status": "not configured", "detail": "WEBHOOK_SECRET not set"})
    if not is_db_ready():
        return JSONResponse(status_code=503, content={"status": "not ready", "detail": "Database not ready"})
    return HealthResponse(status="ok")


@app.get("/metrics", response_class=PlainTextResponse)
async def metrics_endpoint():
    return PlainTextResponse(content=get_metrics().format_metrics(), media_type="text/plain; charset=utf-8")
