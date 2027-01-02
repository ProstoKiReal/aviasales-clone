from __future__ import annotations

import atexit
import json
import logging
import re
import sys
import time
import uuid
from contextvars import ContextVar, Token
from datetime import UTC, datetime

from fastapi import FastAPI
from opentelemetry import propagate, trace
from opentelemetry.baggage.propagation import W3CBaggagePropagator
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
    OTLPSpanExporter,
)
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.propagators.composite import CompositePropagator
from opentelemetry.propagators.textmap import TextMapPropagator
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.sampling import ParentBasedTraceIdRatio
from opentelemetry.trace import SpanKind
from opentelemetry.trace.propagation.tracecontext import (
    TraceContextTextMapPropagator,
)
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from user_service.config import Config

logger = logging.getLogger(__name__)

_request_id: ContextVar[str] = ContextVar("request_id", default="")

_SENSITIVE_KEY_PARTS = (
    "authorization",
    "cookie",
    "password",
    "passwd",
    "secret",
    "token",
    "otp",
    "credential",
)
_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_RESERVED_LOG_RECORD_ATTRS = frozenset(
    {*vars(logging.makeLogRecord({})), "message", "asctime", "taskName"}
)
_instrumentation_lock = False


def _redact_value(key: str, value: object) -> object:
    lowered = key.lower()
    if any(part in lowered for part in _SENSITIVE_KEY_PARTS):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {
            str(k): _redact_value(str(k), v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(key, item) for item in value]
    return value


def _trace_context() -> tuple[str | None, str | None]:
    span = trace.get_current_span()
    if span is None:
        return None, None
    context = span.get_span_context()
    if not context.is_valid:
        return None, None
    return f"{context.trace_id:032x}", f"{context.span_id:016x}"


class JsonFormatter(logging.Formatter):
    def __init__(self, service: str) -> None:
        super().__init__()
        self._service = service

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "level": record.levelname,
            "service": self._service,
            "logger": record.name,
            "message": record.getMessage(),
        }

        request_id = _request_id.get()
        if request_id:
            payload["request_id"] = request_id

        trace_id, span_id = _trace_context()
        if trace_id:
            payload["trace_id"] = trace_id
        if span_id:
            payload["span_id"] = span_id

        for key, value in record.__dict__.items():
            if key in _RESERVED_LOG_RECORD_ATTRS or key.startswith("_"):
                continue
            payload[key] = _redact_value(key, value)

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack"] = self.formatStack(record.stack_info)

        return json.dumps(payload, ensure_ascii=False, default=str, separators=(",", ":"))


def configure_logging(config: Config) -> None:
    level = getattr(logging, config.observability.LOG_LEVEL.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(config.app.NAME))

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)

    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger_ = logging.getLogger(name)
        logger_.handlers = []
        logger_.propagate = True
    logging.getLogger("uvicorn.access").disabled = True
    logging.getLogger("opentelemetry").setLevel(logging.WARNING)
    # Library request logs may contain URL query parameters or message
    # payloads (OTP/verification tokens); keep them out of the central logs.
    for noisy in ("httpx", "httpcore", "aio_pika", "aiormq"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    # FastStream installs its own non-JSON handlers on these loggers. Reuse the
    # structured handler so broker logs also land in the central log pipeline.
    for faststream_logger in (
        "faststream",
        "faststream.access.rabbit",
        "faststream.access.outbox",
    ):
        logger_ = logging.getLogger(faststream_logger)
        logger_.handlers = [handler]
        logger_.propagate = False
        logger_.setLevel(logging.WARNING if faststream_logger == "faststream" else logging.INFO)


def _normalize_request_id(raw: str | None) -> str:
    if raw and _REQUEST_ID_RE.fullmatch(raw.strip()):
        return raw.strip()
    return uuid.uuid4().hex


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp, service: str) -> None:
        self.app = app
        self.service = service

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {
            key.decode("latin-1").lower(): value.decode("latin-1")
            for key, value in scope.get("headers", [])
        }
        request_id = _normalize_request_id(headers.get("x-request-id"))
        token: Token[str] = _request_id.set(request_id)
        started = time.perf_counter()
        status_code = 500

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                response_headers = list(message.get("headers", []))
                response_headers = [
                    (key, value)
                    for key, value in response_headers
                    if key.lower() != b"x-request-id"
                ]
                response_headers.append((b"x-request-id", request_id.encode("latin-1")))
                message = {**message, "headers": response_headers}
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception:
            logger.exception(
                "http request failed",
                extra={
                    "method": scope.get("method", ""),
                    "path": scope.get("path", ""),
                    "status": 500,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                },
            )
            raise
        finally:
            route = scope.get("route")
            route_path = getattr(route, "path", None) or scope.get("path", "")
            logger.info(
                "http request",
                extra={
                    "method": scope.get("method", ""),
                    "path": scope.get("path", ""),
                    "route": route_path,
                    "status": status_code,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                },
            )
            _request_id.reset(token)


def _instrument_libraries(provider: TracerProvider) -> None:
    global _instrumentation_lock
    if _instrumentation_lock:
        return
    _instrumentation_lock = True

    SQLAlchemyInstrumentor().instrument(tracer_provider=provider)
    HTTPXClientInstrumentor().instrument(tracer_provider=provider)
    RedisInstrumentor().instrument(tracer_provider=provider)


def setup_tracing(app: FastAPI, config: Config) -> TracerProvider | None:
    endpoint = config.observability.OTEL_EXPORTER_OTLP_ENDPOINT.strip()
    if not endpoint:
        return None

    provider = TracerProvider(
        resource=Resource.create(
            {
                "service.name": config.app.NAME,
                "service.version": "0.1.0",
                "deployment.environment.name": config.app.MODE,
            }
        ),
        sampler=ParentBasedTraceIdRatio(
            config.observability.OTEL_TRACES_SAMPLE_RATIO,
        ),
    )
    exporter = OTLPSpanExporter(
        endpoint=endpoint,
        insecure=endpoint.startswith("http://"),
    )
    provider.add_span_processor(BatchSpanProcessor(exporter))

    trace.set_tracer_provider(provider)
    propagator: TextMapPropagator = CompositePropagator(
        [TraceContextTextMapPropagator(), W3CBaggagePropagator()]
    )
    propagate.set_global_textmap(propagator)

    _instrument_libraries(provider)
    # Register the request logging middleware first so the OpenTelemetry
    # middleware added below wraps it and the active span is visible in logs.
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    atexit.register(provider.shutdown)
    return provider


# Re-exported for outbox instrumentation.
__all__ = [
    "JsonFormatter",
    "RequestContextMiddleware",
    "SpanKind",
    "configure_logging",
    "setup_tracing",
]
