import json
import logging

from opentelemetry.sdk.trace import TracerProvider

from user_service.setup.observability import JsonFormatter


def _record(**extra: object) -> logging.LogRecord:
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="hello",
        args=(),
        exc_info=None,
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_json_formatter_includes_trace_context():
    tracer = TracerProvider().get_tracer("test")
    formatter = JsonFormatter("user-service")

    with tracer.start_as_current_span("request") as span:
        payload = json.loads(formatter.format(_record()))

    assert payload["service"] == "user-service"
    assert payload["message"] == "hello"
    assert payload["trace_id"] == f"{span.get_span_context().trace_id:032x}"
    assert payload["span_id"] == f"{span.get_span_context().span_id:016x}"


def test_json_formatter_redacts_sensitive_fields():
    formatter = JsonFormatter("user-service")
    record = _record(
        authorization="Bearer secret",
        verification_token="token-value",
        nested={"otp_code": "123456", "safe": "ok"},
        route="/api/test",
    )

    payload = json.loads(formatter.format(record))

    assert payload["authorization"] == "[REDACTED]"
    assert payload["verification_token"] == "[REDACTED]"
    assert payload["nested"]["otp_code"] == "[REDACTED]"
    assert payload["nested"]["safe"] == "ok"
    assert payload["route"] == "/api/test"
