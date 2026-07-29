#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REPORTS_DIR="$ROOT_DIR/reports"
RESULTS_DIR="$REPORTS_DIR/allure-results-core-monitoring"
ALLURE_DIR="$REPORTS_DIR/allure-report-core-monitoring"
PYTEST_HTML="$REPORTS_DIR/core_monitoring_smoke.html"

cd "$ROOT_DIR"
mkdir -p "$REPORTS_DIR"

python3 -m pytest tests/selenium/test_core_monitoring_smoke.py \
  --slow-mo 0 \
  --html="$PYTEST_HTML" \
  --self-contained-html \
  --alluredir="$RESULTS_DIR"

allure generate "$RESULTS_DIR" -o "$ALLURE_DIR" --clean

echo "Pytest HTML: $PYTEST_HTML"
echo "Allure report: $ALLURE_DIR"
echo "Open Allure: allure open $ALLURE_DIR"
