#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REPORTS_DIR="$ROOT_DIR/reports"
ALLURE_RESULTS_DIR="$REPORTS_DIR/allure-results-selenium-final"
ALLURE_REPORT_DIR="$REPORTS_DIR/allure-report-selenium-final"
PYTEST_HTML="$REPORTS_DIR/selenium_new_feature_final.html"
PROGRESS_HTML="$REPORTS_DIR/progress.html"
PYTEST_TARGET="tests/selenium/test_new_feature_suite.py"
PORT="${ALLURE_PORT:-8768}"
SERVER_TTL="${ALLURE_SERVER_TTL:-1800}"
NO_OPEN=0
PID_FILE=""
PORT_FILE=""
SERVER_PID=""

usage() {
  cat <<EOF
用法:
  $(basename "$0") [--port PORT] [--server-ttl SEC] [--no-open]

参数:
  --port PORT   指定 Allure 本地服务端口，默认 8768
  --server-ttl  Allure 本地服务自动清理秒数，默认 1800
  --no-open     只执行测试和生成报告，不自动打开浏览器
  -h, --help    显示帮助
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --port)
      PORT="${2:-}"
      shift 2
      ;;
    --server-ttl)
      SERVER_TTL="${2:-}"
      shift 2
      ;;
    --no-open)
      NO_OPEN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "未知参数: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if ! [[ "$PORT" =~ ^[0-9]+$ ]]; then
  echo "端口无效: $PORT" >&2
  exit 1
fi

if ! [[ "$SERVER_TTL" =~ ^[0-9]+$ ]]; then
  echo "自动清理秒数无效: $SERVER_TTL" >&2
  exit 1
fi

require_cmd() {
  local cmd="$1"
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "缺少命令: $cmd" >&2
    exit 1
  fi
}

require_python_module() {
  local module="$1"
  if ! python3 -c "import ${module}" >/dev/null 2>&1; then
    echo "缺少 Python 模块: ${module}" >&2
    exit 1
  fi
}

find_free_port() {
  local port="$1"
  while lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; do
    port=$((port + 1))
  done
  echo "$port"
}

wait_for_http() {
  local url="$1"
  local attempt
  for attempt in $(seq 1 20); do
    if curl -sS --max-time 2 "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 0.5
  done
  return 1
}

tracked_pid_for_port() {
  local port="$1"
  lsof -nP -iTCP:"$port" -sTCP:LISTEN -t 2>/dev/null | head -n 1 || true
}

stop_tracked_allure_server() {
  if [[ ! -f "$PID_FILE" || ! -f "$PORT_FILE" ]]; then
    return 0
  fi
  local pid port listening_pid
  pid="$(cat "$PID_FILE" 2>/dev/null || true)"
  port="$(cat "$PORT_FILE" 2>/dev/null || true)"
  if [[ -n "$pid" && -n "$port" ]]; then
    listening_pid="$(tracked_pid_for_port "$port")"
    if [[ "$listening_pid" == "$pid" ]]; then
      kill "$pid" >/dev/null 2>&1 || true
      sleep 1
      kill -9 "$pid" >/dev/null 2>&1 || true
    fi
  fi
  rm -f "$PID_FILE" "$PORT_FILE"
}

schedule_server_cleanup() {
  local pid="$1"
  local port="$2"
  local ttl="$3"
  local pid_file="$4"
  local port_file="$5"
  nohup bash -c "
    sleep '$ttl'
    listening_pid=\$(lsof -nP -iTCP:'$port' -sTCP:LISTEN -t 2>/dev/null | head -n 1 || true)
    if [ \"\$listening_pid\" = '$pid' ]; then
      kill '$pid' >/dev/null 2>&1 || true
      sleep 1
      kill -9 '$pid' >/dev/null 2>&1 || true
    fi
    rm -f '$pid_file' '$port_file'
  " >/dev/null 2>&1 &
}

require_cmd python3
require_python_module pytest
require_cmd allure
require_cmd open
require_cmd curl
require_cmd lsof

cd "$ROOT_DIR"
mkdir -p "$REPORTS_DIR" "$ROOT_DIR/tmp"
PID_FILE="$ROOT_DIR/tmp/allure_http_server.pid"
PORT_FILE="$ROOT_DIR/tmp/allure_http_server.port"

echo "前置清理旧的 Allure 本地服务..."
stop_tracked_allure_server

ensure_progress_placeholder() {
  if [[ -f "$PROGRESS_HTML" ]]; then
    return 0
  fi
  cat >"$PROGRESS_HTML" <<EOF
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="2">
  <title>测试执行进度</title>
</head>
<body>
  <h1>测试执行进度</h1>
  <p>进度页已创建，等待 pytest 开始写入实时进度...</p>
</body>
</html>
EOF
}

echo "打开进度页..."
if [[ "$NO_OPEN" -eq 0 ]]; then
  ensure_progress_placeholder
  open "$PROGRESS_HTML"
fi

echo "执行 Selenium 回归..."
python3 -m pytest "$PYTEST_TARGET" \
  --headed \
  --html="$PYTEST_HTML" \
  --self-contained-html \
  --alluredir="$ALLURE_RESULTS_DIR"

echo "生成 Allure 报告..."
allure generate "$ALLURE_RESULTS_DIR" -o "$ALLURE_REPORT_DIR" --clean

SERVER_PORT="$(find_free_port "$PORT")"
SERVER_URL="http://127.0.0.1:$SERVER_PORT/"
SERVER_LOG="$ROOT_DIR/tmp/allure_http_${SERVER_PORT}.log"

echo "启动 Allure 本地服务: $SERVER_URL"
nohup python3 -m http.server "$SERVER_PORT" --bind 127.0.0.1 --directory "$ALLURE_REPORT_DIR" \
  >"$SERVER_LOG" 2>&1 &
SERVER_PID="$!"
printf '%s\n' "$SERVER_PID" >"$PID_FILE"
printf '%s\n' "$SERVER_PORT" >"$PORT_FILE"

if ! wait_for_http "$SERVER_URL"; then
  stop_tracked_allure_server
  echo "Allure 本地服务启动失败，请检查日志: $SERVER_LOG" >&2
  exit 1
fi

schedule_server_cleanup "$SERVER_PID" "$SERVER_PORT" "$SERVER_TTL" "$PID_FILE" "$PORT_FILE"

echo "Pytest HTML: $PYTEST_HTML"
echo "Allure URL: $SERVER_URL"
echo "Allure 自动清理: ${SERVER_TTL}s 后释放端口"

if [[ "$NO_OPEN" -eq 0 ]]; then
  echo "打开 Pytest HTML 报告..."
  open "$PYTEST_HTML"
  echo "打开 Allure 报告..."
  open "$SERVER_URL"
fi

echo "完成。"
