import base64
import json
import re
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.models.task import TaskSummary

REPORT_JSON_BEGIN = "KUBERUNNER_REPORT_JSON_BEGIN"
REPORT_JSON_END = "KUBERUNNER_REPORT_JSON_END"
REPORT_HTML_BEGIN = "KUBERUNNER_REPORT_HTML_BEGIN"
REPORT_HTML_END = "KUBERUNNER_REPORT_HTML_END"


def extract_report_from_logs(log_lines: list[str]) -> tuple[dict[str, Any] | None, bytes | None, bytes | None]:
    text = "\n".join(log_lines)
    json_data = _extract_block(text, REPORT_JSON_BEGIN, REPORT_JSON_END)
    html_data = _extract_block(text, REPORT_HTML_BEGIN, REPORT_HTML_END)

    summary = None
    json_bytes = None
    html_bytes = None

    if json_data:
        try:
            json_bytes = base64.b64decode(json_data)
            report = json.loads(json_bytes)
            summary = _parse_pytest_json_report(report)
        except (json.JSONDecodeError, ValueError):
            summary = None

    if html_data:
        try:
            html_bytes = base64.b64decode(html_data)
        except ValueError:
            html_bytes = None

    return summary, json_bytes, html_bytes


def _extract_block(text: str, begin: str, end: str) -> str | None:
    pattern = re.compile(
        rf"{re.escape(begin)}\s*\n(.*?)\n{re.escape(end)}",
        re.DOTALL,
    )
    match = pattern.search(text)
    if not match:
        return None
    return match.group(1).strip()


def _parse_pytest_json_report(report: dict[str, Any]) -> dict[str, Any]:
    summary = report.get("summary", {})
    return TaskSummary(
        total=summary.get("total", 0),
        passed=summary.get("passed", 0),
        failed=summary.get("failed", 0),
        error=summary.get("error", 0),
    ).model_dump()


async def save_reports(
    task_id: str,
    json_bytes: bytes | None,
    html_bytes: bytes | None,
) -> str | None:
    settings = get_settings()
    report_dir = settings.resolve_reports_dir() / task_id
    report_dir.mkdir(parents=True, exist_ok=True)

    saved = False
    if json_bytes:
        (report_dir / "report.json").write_bytes(json_bytes)
        saved = True
    if html_bytes:
        (report_dir / "report.html").write_bytes(html_bytes)
        saved = True

    if saved:
        return str(report_dir)
    return None


def get_report_file(task_id: str, prefer_html: bool = True) -> Path | None:
    settings = get_settings()
    report_dir = settings.resolve_reports_dir() / task_id
    if not report_dir.exists():
        return None

    if prefer_html:
        html_path = report_dir / "report.html"
        if html_path.exists():
            return html_path

    json_path = report_dir / "report.json"
    if json_path.exists():
        return json_path

    return None


def delete_report_dir(task_id: str) -> None:
    settings = get_settings()
    report_dir = settings.resolve_reports_dir() / task_id
    if report_dir.exists():
        for path in report_dir.iterdir():
            path.unlink()
        report_dir.rmdir()
