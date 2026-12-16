#!/usr/bin/env python3
"""Resume eventos JSON de violações CSP emitidos pelo endpoint /csp-report."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Iterable
from urllib.parse import urlsplit

GTM_MARKERS = ("googletagmanager", "google-analytics", "analytics.google")


def _is_gtm_event(event: dict) -> bool:
    values = (
        event.get("blocked_uri"),
        event.get("source_file"),
        event.get("document_uri"),
    )
    return any(
        marker in str(value).lower()
        for value in values
        if value
        for marker in GTM_MARKERS
    )


def _host(value: str | None) -> str:
    if not value:
        return "desconhecida"
    parsed = urlsplit(value)
    return parsed.netloc or value


def read_events(paths: Iterable[Path]) -> tuple[list[dict], int]:
    """Lê JSON mesmo quando há prefixo do logger antes do objeto."""
    events: list[dict] = []
    invalid = 0
    for path in paths:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            marker = line.find("{")
            if marker < 0:
                continue
            try:
                event = json.loads(line[marker:])
            except json.JSONDecodeError:
                invalid += 1
                continue
            if event.get("event") == "csp_violation":
                events.append(event)
    return events, invalid


def build_report(events: list[dict], invalid: int = 0) -> dict:
    return {
        "event": "csp_report_summary",
        "total_events": len(events),
        "gtm_events": sum(_is_gtm_event(event) for event in events),
        "invalid_json_lines": invalid,
        "by_directive": dict(Counter(event.get("violated_directive", "desconhecida") for event in events)),
        "by_blocked_host": dict(Counter(_host(event.get("blocked_uri")) for event in events)),
        "by_document": dict(Counter(event.get("document_uri", "desconhecido") for event in events)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", nargs="?", default="logs/precificador.log", help="arquivo de log principal")
    parser.add_argument("--gtm-only", action="store_true", help="considera apenas eventos relacionados ao GTM")
    parser.add_argument("--json", action="store_true", help="emite somente JSON")
    args = parser.parse_args()

    paths = [Path(args.log)]
    events, invalid = read_events(paths)
    if args.gtm_only:
        events = [event for event in events if _is_gtm_event(event)]
    report = build_report(events, invalid)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"Eventos CSP: {report['total_events']}")
        print(f"Eventos relacionados ao GTM: {report['gtm_events']}")
        print(f"Linhas JSON inválidas: {report['invalid_json_lines']}")
        print("\nPor diretiva:")
        for key, value in sorted(report["by_directive"].items(), key=lambda item: (-item[1], item[0])):
            print(f"  {value:>5}  {key}")
        print("\nPor host bloqueado:")
        for key, value in sorted(report["by_blocked_host"].items(), key=lambda item: (-item[1], item[0])):
            print(f"  {value:>5}  {key}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
