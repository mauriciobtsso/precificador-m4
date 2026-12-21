import json
import logging

from flask import make_response, request
from flask.logging import default_handler
from sqlalchemy import text

from app import db
from app.telemetry import (
    log_request_telemetry,
    start_request_telemetry,
    timed_external_request,
)


def test_request_telemetry_aggregates_sql_and_external_calls_without_sensitive_data(
    app, caplog, monkeypatch
):
    assert default_handler not in app.logger.handlers

    class FakeResponse:
        status_code = 204

    requested = {}

    def fake_post(url, **kwargs):
        requested.update(url=url, kwargs=kwargs)
        return FakeResponse()

    monkeypatch.setattr("app.telemetry.requests.post", fake_post)

    monkeypatch.setenv("M4_REQUEST_METRICS_SAMPLE_RATE", "1.0")
    caplog.set_level(logging.INFO, logger="app")
    with app.test_request_context("/catalogo/?session=SECRET_QUERY"):
        rule, values = app.url_map.bind_to_environ(request.environ).match(return_rule=True)
        request.url_rule = rule
        request.view_args = values
        request.environ["werkzeug.endpoint"] = rule.endpoint
        start_request_telemetry()

        db.session.execute(text("SELECT 1"))
        timed_external_request(
            "test.partner", "POST", "https://partner.example.test/check?token=SECRET_TOKEN",
            json={"cpf": "SECRET_CPF"},
        )
        response = log_request_telemetry(make_response("ok", 200), app.logger)

    assert response.status_code == 200
    assert "SECRET_TOKEN" in requested["url"]  # O wrapper mantém a requisição funcional.
    assert requested["kwargs"]["json"] == {"cpf": "SECRET_CPF"}

    messages = [
        record.getMessage()
        for record in caplog.records
        if '"event":"request_telemetry"' in record.getMessage()
    ]
    assert messages
    event = json.loads(messages[-1])
    assert event["endpoint"] == rule.endpoint
    assert event["route"] == rule.rule
    assert event["status"] == 200
    assert event["duration_ms"] >= 0
    assert event["sql_count"] >= 1
    assert event["sql_ms"] >= 0
    assert event["external_calls"]["test.partner"]["count"] == 1
    assert event["external_calls"]["test.partner"]["statuses"] == {"204": 1}
    assert event["external_calls"]["test.partner"]["duration_ms"] >= 0
    assert event["other_ms"] >= 0
    assert "SECRET_QUERY" not in messages[-1]
    assert "SECRET_TOKEN" not in messages[-1]
    assert "SECRET_CPF" not in messages[-1]
