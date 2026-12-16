#!/usr/bin/env python3
"""Run incremental frontend lint and accessibility/security governance checks."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = ROOT / "docs" / "frontend-governance-baseline.json"

CDN_HOSTS = {
    "ajax.googleapis.com",
    "cdnjs.cloudflare.com",
    "cdn.jsdelivr.net",
    "code.jquery.com",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "unpkg.com",
    "use.fontawesome.com",
}
VERSION_RE = re.compile(r"(?:^|[/@_-])v?\d+\.\d+(?:\.\d+)?(?:[-+][A-Za-z0-9.-]+)?(?:$|[/_.-])", re.I)
SRI_RE = re.compile(r"^sha384-[A-Za-z0-9+/]+={0,2}$")


def add_issue(findings: dict[str, Counter], tool: str, path: str, rule: str) -> None:
    findings[tool + ":" + path][rule] += 1


class TemplateAudit(HTMLParser):
    """Collect conservative checks from HTML and Jinja template source."""

    def __init__(self, source: str, relative_path: str):
        super().__init__(convert_charrefs=True)
        self.source = source
        self.relative_path = relative_path
        self.findings: Counter = Counter()
        self.labels_for: set[str] = set()
        self.controls: list[tuple[str, bool, bool]] = []
        self.label_stack: list[bool] = []
        self.form_depth = 0

    @staticmethod
    def _attrs(attrs: list[tuple[str, str | None]]) -> dict[str, str]:
        return {name.lower(): (value or "") for name, value in attrs}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_map = self._attrs(attrs)
        if tag == "form":
            self.form_depth += 1
        elif tag == "label":
            target = attrs_map.get("for", "").strip()
            if target:
                self.labels_for.add(target)
            self.label_stack.append(True)
        elif tag == "img":
            width = attrs_map.get("width", "").strip()
            height = attrs_map.get("height", "").strip()
            style = attrs_map.get("style", "")
            dimensions = bool(width and height) or bool(re.search(r"(?:^|;)\s*aspect-ratio\s*:", style, re.I))
            if not dimensions:
                self.findings["img-dimensions"] += 1
        elif tag in {"input", "select", "textarea"} and self.form_depth:
            input_type = attrs_map.get("type", "").strip().lower()
            if tag != "input" or input_type not in {"hidden", "submit", "button", "reset", "image"}:
                self.controls.append(
                    (
                        attrs_map.get("id", "").strip(),
                        bool(self.label_stack),
                        bool(attrs_map.get("aria-label", "").strip() or attrs_map.get("aria-labelledby", "").strip()),
                    )
                )
        elif tag == "script":
            src = attrs_map.get("src", "").strip()
            if src:
                self._check_cdn(src, attrs_map)
        elif tag == "link":
            rel = set(attrs_map.get("rel", "").lower().split())
            is_stylesheet = "stylesheet" in rel or ("preload" in rel and attrs_map.get("as", "").lower() == "style")
            if is_stylesheet:
                href = attrs_map.get("href", "").strip()
                if href:
                    self._check_cdn(href, attrs_map)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == "form" and self.form_depth:
            self.form_depth -= 1
        elif tag == "label" and self.label_stack:
            self.label_stack.pop()

    def _check_cdn(self, url: str, attrs: dict[str, str]) -> None:
        if "{{" in url or "{%" in url:
            return
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower()
        if not host or host.endswith(".m4tatica.com.br") or host == "m4tatica.com.br":
            return
        if host not in CDN_HOSTS and not host.startswith("cdn."):
            return
        versioned = bool(VERSION_RE.search(parsed.path)) or any(
            key.lower() in {"v", "ver", "version"} and value.strip()
            for key, value in (part.split("=", 1) if "=" in part else (part, "") for part in parsed.query.split("&") if part)
        )
        if not versioned:
            self.findings["cdn-version"] += 1
        if not SRI_RE.fullmatch(attrs.get("integrity", "").strip()):
            self.findings["cdn-sri"] += 1
        if attrs.get("crossorigin", "").strip().lower() != "anonymous":
            self.findings["cdn-crossorigin"] += 1
        if attrs.get("referrerpolicy", "").strip().lower() not in {"no-referrer", "strict-origin-when-cross-origin"}:
            self.findings["cdn-referrerpolicy"] += 1

    def finish(self) -> Counter:
        explicit = self.labels_for
        for control_id, nested_label, aria_name in self.controls:
            if not (nested_label or aria_name or (control_id and control_id in explicit)):
                self.findings["form-control-label"] += 1
        return self.findings


def audit_templates() -> dict[str, Counter]:
    results: dict[str, Counter] = defaultdict(Counter)
    for path in sorted((ROOT / "app").rglob("*.html")):
        relative = path.relative_to(ROOT).as_posix()
        audit = TemplateAudit(path.read_text(encoding="utf-8", errors="replace"), relative)
        try:
            audit.feed(audit.source)
            counts = audit.finish()
        except Exception as exc:  # noqa: BLE001 - report malformed input instead of hiding it
            counts = Counter({"template-parser-error": 1})
            print(f"HTML audit parser failed for {relative}: {exc}", file=sys.stderr)
        if counts:
            results["semantic:" + relative].update(counts)
    return dict(results)


def _relative_source(source: str) -> str:
    source = source.removeprefix("file://")
    path = Path(source)
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except (OSError, ValueError):
        return source.replace("\\", "/")


def _record_sarif(findings: dict[str, Counter], tool: str, payload: dict) -> None:
    for run in payload.get("runs", []):
        for result in run.get("results", []):
            locations = result.get("locations") or []
            if not locations:
                continue
            uri = locations[0].get("physicalLocation", {}).get("artifactLocation", {}).get("uri", "")
            if not uri:
                continue
            path = _relative_source(uri)
            rule = str(result.get("ruleId", "unknown"))
            findings[tool + ":" + path][rule] += 1


def _run(command: list[str], *, tool: str) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError(f"Comando obrigatório ausente ({tool}): {command[0]}") from exc
    return result


def collect_linter_findings() -> dict[str, Counter]:
    findings: dict[str, Counter] = defaultdict(Counter)

    html_files = sorted((ROOT / "app").rglob("*.html"))
    if html_files:
        result = _run(
            ["djlint", "--lint", "--sarif", "--profile", "jinja", "--ignore", "H021,H025", "app"],
            tool="DjLint",
        )
        try:
            _record_sarif(findings, "djlint", json.loads(result.stdout))
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"DjLint não produziu SARIF válido. stderr: {result.stderr[-1000:]}") from exc
        if result.returncode not in (0, 1):
            raise RuntimeError(f"DjLint falhou ao executar: {result.stderr[-1000:]}")

    css_files = sorted(
        path for path in (ROOT / "app").rglob("*.css")
        if "vendor" not in path.parts and not path.name.endswith(".min.css")
    )
    if css_files:
        command = ["node_modules/.bin/stylelint", "--formatter", "json", *[p.relative_to(ROOT).as_posix() for p in css_files]]
        result = _run(command, tool="Stylelint")
        output = result.stderr.strip() or result.stdout.strip()
        try:
            reports = json.loads(output) if output else []
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Stylelint não produziu JSON válido. stderr: {output[-1000:]}") from exc
        for report in reports:
            source = _relative_source(report.get("source", ""))
            for warning in report.get("warnings", []):
                findings["stylelint:" + source][str(warning.get("rule", "unknown"))] += 1
            for _parse_error in report.get("parseErrors", []):
                findings["stylelint:" + source]["parse-error"] += 1
        if result.returncode not in (0, 2):
            raise RuntimeError(f"Stylelint falhou ao executar: {output[-1000:]}")

    js_files = sorted(
        path for path in (ROOT / "app").rglob("*.js")
        if "vendor" not in path.parts and not path.name.endswith(".min.js")
    )
    if js_files:
        command = ["node_modules/.bin/eslint", "--format", "json", *[p.relative_to(ROOT).as_posix() for p in js_files]]
        result = _run(command, tool="ESLint")
        try:
            reports = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"ESLint não produziu JSON válido. stdout: {result.stdout[-1000:]} stderr: {result.stderr[-1000:]}") from exc
        for report in reports:
            source = _relative_source(report.get("filePath", ""))
            for item in report.get("messages", []):
                if item.get("ruleId"):
                    findings["eslint:" + source][str(item["ruleId"])] += 1
                elif item.get("fatal"):
                    findings["eslint:" + source]["parse-error"] += 1
        if result.returncode not in (0, 1):
            raise RuntimeError(f"ESLint falhou ao executar: {result.stderr[-1000:]}")

    findings.update(audit_templates())
    return dict(findings)


def _normalize(data: dict) -> dict[str, dict[str, int]]:
    normalized: dict[str, dict[str, int]] = {}
    for key, rules in data.items():
        if rules:
            normalized[str(key)] = {str(rule): int(count) for rule, count in sorted(rules.items()) if int(count) > 0}
    return dict(sorted((key, value) for key, value in normalized.items() if value))


def regressions(baseline: dict, current: dict) -> list[tuple[str, str, int, int]]:
    baseline = _normalize(baseline)
    current = _normalize(current)
    changes: list[tuple[str, str, int, int]] = []
    for file_key in sorted(set(baseline) | set(current)):
        old_rules = baseline.get(file_key, {})
        new_rules = current.get(file_key, {})
        for rule in sorted(set(old_rules) | set(new_rules)):
            before = old_rules.get(rule, 0)
            after = new_rules.get(rule, 0)
            if after > before:
                changes.append((file_key, rule, before, after))
    return changes


def ratchet_baseline(baseline: dict, current: dict) -> tuple[dict | None, list[tuple[str, str, int, int]]]:
    """Return a reduced baseline only when no file/rule limit increases."""
    problems = regressions(baseline, current)
    if problems:
        return None, problems
    return _normalize(current), []


def totals(data: dict) -> Counter:
    result = Counter()
    for key, rules in _normalize(data).items():
        result[key.split(":", 1)[0]] += sum(rules.values())
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ratchet-baseline",
        "--update-baseline",
        dest="ratchet_baseline",
        action="store_true",
        help="reduz a baseline somente quando nenhum limite por arquivo/regra aumentar",
    )
    args = parser.parse_args()

    try:
        current = _normalize(collect_linter_findings())
    except RuntimeError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2

    if args.ratchet_baseline:
        if not BASELINE_PATH.exists():
            print(f"ERRO: baseline ausente: {BASELINE_PATH.relative_to(ROOT)}", file=sys.stderr)
            return 2
        baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
        reduced, problems = ratchet_baseline(baseline, current)
        if problems:
            print("Redução da baseline recusada: os limites não podem aumentar:")
            for file_key, rule, before, after in problems:
                print(f"- {file_key} [{rule}]: {before} → {after}")
            return 1
        BASELINE_PATH.write_text(json.dumps(reduced, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Baseline reduzida de modo monotônico: {BASELINE_PATH.relative_to(ROOT)}")
        print("Achados atuais: " + ", ".join(f"{tool}={count}" for tool, count in sorted(totals(current).items())))
        return 0

    if not BASELINE_PATH.exists():
        print(f"ERRO: baseline ausente: {BASELINE_PATH.relative_to(ROOT)}", file=sys.stderr)
        return 2
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    problems = regressions(baseline, current)
    if problems:
        print("Regressões de governança frontend encontradas (arquivo/regra: baseline → atual):")
        for file_key, rule, before, after in problems:
            print(f"- {file_key} [{rule}]: {before} → {after}")
        return 1

    print("Checks de governança frontend aprovados: nenhum achado aumentou em relação ao baseline.")
    print("Achados atuais (legado conhecido, sem aumento): " + ", ".join(f"{tool}={count}" for tool, count in sorted(totals(current).items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
