"""Métricas leves e sem dados pessoais para diagnosticar latência HTTP."""

import json
import logging
import os
import random
import time
import uuid

import requests
from flask import g, has_request_context, request
from sqlalchemy import event
from sqlalchemy.engine import Engine

_logger = logging.getLogger("app.telemetry")
_SQL_LISTENERS_INSTALLED = False


def _add_sql_duration(execution_context):
    """Acumula duração SQL sem reter statement, parâmetros ou resultado."""
    if execution_context is None:
        return
    started = getattr(execution_context, "_m4_telemetry_started", None)
    if started is None:
        return
    execution_context._m4_telemetry_started = None
    if not has_request_context() or not hasattr(g, "_m4_sql_count"):
        return
    g._m4_sql_count += 1
    g._m4_sql_ms += (time.perf_counter() - started) * 1000


def _before_sql_execute(connection, cursor, statement, parameters, context, executemany):
    # O contexto da execução é local à consulta/conexão; não guardar SQL nem bind values.
    if has_request_context() and hasattr(g, "_m4_sql_count") and context is not None:
        context._m4_telemetry_started = time.perf_counter()


def _after_sql_execute(connection, cursor, statement, parameters, context, executemany):
    _add_sql_duration(context)


def _sql_execution_error(exception_context):
    _add_sql_duration(getattr(exception_context, "execution_context", None))


def install_sql_telemetry():
    """Instala listeners uma única vez, inclusive quando a factory roda nos testes."""
    global _SQL_LISTENERS_INSTALLED
    if _SQL_LISTENERS_INSTALLED:
        return
    event.listen(Engine, "before_cursor_execute", _before_sql_execute)
    event.listen(Engine, "after_cursor_execute", _after_sql_execute)
    event.listen(Engine, "handle_error", _sql_execution_error)
    _SQL_LISTENERS_INSTALLED = True


def timed_external_request(service, method, url, **kwargs):
    """Executa requests e agrega duração/status por rótulo estático de serviço.

    O chamador fornece um rótulo fixo (p.ex. ``shipping``); URL, headers,
    parâmetros, payloads e mensagens de exceção nunca são incluídos nas métricas.
    """
    started = time.perf_counter()
    status = None
    outcome = "ok"
    try:
        request_method = getattr(requests, method.lower())
        response = request_method(url, **kwargs)
        status = response.status_code
        return response
    except Exception as exc:
        outcome = type(exc).__name__
        raise
    finally:
        if has_request_context() and hasattr(g, "_m4_external_calls"):
            bucket = g._m4_external_calls.setdefault(
                service, {"count": 0, "duration_ms": 0.0, "statuses": {}, "errors": {}}
            )
            bucket["count"] += 1
            bucket["duration_ms"] += (time.perf_counter() - started) * 1000
            if status is not None:
                key = str(status)
                bucket["statuses"][key] = bucket["statuses"].get(key, 0) + 1
            elif outcome != "ok":
                bucket["errors"][outcome] = bucket["errors"].get(outcome, 0) + 1


def start_request_telemetry():
    g._m4_request_started = time.perf_counter()
    g._m4_request_id = uuid.uuid4().hex[:16]
    g._m4_sql_count = 0
    g._m4_sql_ms = 0.0
    g._m4_external_calls = {}


def log_request_telemetry(response, logger=None):
    """Registra tempos por endpoint, sem URL dinâmica, IP, usuário ou query string."""
    started = getattr(g, "_m4_request_started", None)
    if started is None:
        return response

    total_ms = (time.perf_counter() - started) * 1000
    sql_ms = float(getattr(g, "_m4_sql_ms", 0.0))
    external_calls = getattr(g, "_m4_external_calls", {})
    external_ms = sum(item["duration_ms"] for item in external_calls.values())
    threshold = float(os.getenv("M4_SLOW_REQUEST_MS", "1500"))
    try:
        sample_rate = min(1.0, max(0.0, float(os.getenv("M4_REQUEST_METRICS_SAMPLE_RATE", "0.1"))))
    except (TypeError, ValueError):
        sample_rate = 1.0
    if total_ms < threshold and random.random() >= sample_rate:
        return response

    route = request.url_rule.rule if request.url_rule is not None else "unmatched"
    event_payload = {
        "event": "request_telemetry",
        "request_id": getattr(g, "_m4_request_id", None),
        "method": request.method,
        "endpoint": request.endpoint or "unmatched",
        "route": route,
        "status": response.status_code,
        "duration_ms": round(total_ms, 1),
        "sql_count": int(getattr(g, "_m4_sql_count", 0)),
        "sql_ms": round(sql_ms, 1),
        "external_calls": {
            name: {
                "count": item["count"],
                "duration_ms": round(item["duration_ms"], 1),
                "statuses": item["statuses"],
                "errors": item["errors"],
            }
            for name, item in sorted(external_calls.items())
        },
        "other_ms": round(max(0.0, total_ms - sql_ms - external_ms), 1),
    }
    (logger or _logger).log(
        logging.WARNING if total_ms >= threshold else logging.INFO,
        "%s",
        json.dumps(event_payload, ensure_ascii=False, separators=(",", ":")),
    )
    return response
