#!/bin/sh
set -e

TEST_TYPE="${TEST_TYPE:-all}"
REPORT_JSON="/tmp/report.json"
REPORT_HTML="/tmp/report.html"

case "$TEST_TYPE" in
  api_test)
    TEST_PATH="/tests/test_api_health.py"
    ;;
  unit_test)
    TEST_PATH="/tests/test_unit_sample.py"
    ;;
  *)
    TEST_PATH="/tests"
    ;;
esac

pytest "$TEST_PATH" -v \
  --json-report \
  --json-report-file="$REPORT_JSON" \
  --html="$REPORT_HTML" \
  --self-contained-html

EXIT_CODE=$?

if [ -f "$REPORT_JSON" ]; then
  REPORT_B64=$(base64 -w 0 "$REPORT_JSON" 2>/dev/null || base64 "$REPORT_JSON" | tr -d '\n')
  echo "KUBERUNNER_REPORT_JSON_BEGIN"
  echo "$REPORT_B64"
  echo "KUBERUNNER_REPORT_JSON_END"
fi

if [ -f "$REPORT_HTML" ]; then
  REPORT_HTML_B64=$(base64 -w 0 "$REPORT_HTML" 2>/dev/null || base64 "$REPORT_HTML" | tr -d '\n')
  echo "KUBERUNNER_REPORT_HTML_BEGIN"
  echo "$REPORT_HTML_B64"
  echo "KUBERUNNER_REPORT_HTML_END"
fi

exit $EXIT_CODE
