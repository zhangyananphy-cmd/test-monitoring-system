#!/usr/bin/env bash

# Execute non-admin E2E regression by business module.
# Usage: ./scripts/run_module_regression.sh [all|auth|overview|vitals|patient|bed|device|system]
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REPORT_DIR="$ROOT_DIR/reports/module-regression"
SLOW_MO="${SLOW_MO:-250}"
MODULE="${1:-all}"

mkdir -p "$REPORT_DIR"
cd "$ROOT_DIR"

run_module() {
  local module_id="$1"
  local module_name="$2"
  shift 2

  echo "\n===== ${module_name} (${module_id}) ====="
  python3 -m pytest "$@" \
    --headed \
    --slow-mo "$SLOW_MO" \
    -q \
    --html="$REPORT_DIR/${module_id}.html" \
    --self-contained-html \
    --alluredir="$REPORT_DIR/allure-results-${module_id}"
  allure generate "$REPORT_DIR/allure-results-${module_id}" \
    -o "$REPORT_DIR/allure-report-${module_id}" \
    --clean
}

run_auth() {
  run_module auth "登录、服务器配置、参数校验、修改密码与退出" \
    tests/selenium/test_new_feature_suite.py -k "not admin"
}

run_overview() {
  run_module overview "监测概览" \
    tests/selenium/test_core_monitoring_smoke.py::test_all_patients_page_loads \
    tests/selenium/test_core_monitoring_smoke.py::test_focus_patients_page_loads \
    tests/selenium/test_core_monitoring_smoke.py::test_alert_reminder_page_loads \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-001]' \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-002]' \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-003]'
}

run_vitals() {
  run_module vitals "体征监测" \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-004]'
}

run_patient() {
  run_module patient "患者信息" \
    tests/selenium/test_core_monitoring_smoke.py::test_patient_information_page_loads \
    tests/selenium/test_core_monitoring_smoke.py::test_patient_monitor_record_page_loads \
    tests/selenium/test_core_monitoring_smoke.py::test_admit_patient_name_is_required \
    tests/selenium/test_core_monitoring_smoke.py::test_admit_patient_bed_is_required \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-005]' \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-006]' \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-007]' \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-008]' \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-009]'
}

run_bed() {
  run_module bed "床位与网关" \
    tests/selenium/test_core_monitoring_smoke.py::test_bed_management_page_loads \
    tests/selenium/test_core_monitoring_smoke.py::test_gateway_management_page_loads \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-010]' \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-011]'
}

run_device() {
  run_module device "设备信息" \
    tests/selenium/test_core_monitoring_smoke.py::test_monitoring_devices_page_loads \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-012]'
}

run_system() {
  run_module system "参数设置" \
    tests/selenium/test_core_monitoring_smoke.py::test_warning_value_settings_page_loads \
    'tests/selenium/test_full_page_sweep.py::test_management_page_sweep[PAGE-013]'
}

case "$MODULE" in
  all)
    run_auth
    run_overview
    run_vitals
    run_patient
    run_bed
    run_device
    run_system
    ;;
  auth) run_auth ;;
  overview) run_overview ;;
  vitals) run_vitals ;;
  patient) run_patient ;;
  bed) run_bed ;;
  device) run_device ;;
  system) run_system ;;
  *)
    echo "未知模块: $MODULE" >&2
    echo "可选值: all, auth, overview, vitals, patient, bed, device, system" >&2
    exit 2
    ;;
esac

echo "\n模块报告目录: $REPORT_DIR"
