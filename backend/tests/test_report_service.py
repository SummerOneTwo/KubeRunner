import base64

from app.services.report_service import extract_report_from_logs


def test_extract_report_from_logs():
    report_json = b'{"summary": {"total": 2, "passed": 2, "failed": 0, "error": 0}}'
    report_html = b"<html><body>report</body></html>"
    json_b64 = base64.b64encode(report_json).decode()
    html_b64 = base64.b64encode(report_html).decode()

    logs = [
        "running tests...",
        "KUBERUNNER_REPORT_JSON_BEGIN",
        json_b64,
        "KUBERUNNER_REPORT_JSON_END",
        "KUBERUNNER_REPORT_HTML_BEGIN",
        html_b64,
        "KUBERUNNER_REPORT_HTML_END",
    ]

    summary, json_bytes, html_bytes = extract_report_from_logs(logs)
    assert summary["total"] == 2
    assert summary["passed"] == 2
    assert json_bytes == report_json
    assert html_bytes == report_html
