#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PID_FILE="$ROOT_DIR/tmp/allure_http_server.pid"
PORT_FILE="$ROOT_DIR/tmp/allure_http_server.port"

tracked_pid_for_port() {
  local port="$1"
  lsof -nP -iTCP:"$port" -sTCP:LISTEN -t 2>/dev/null | head -n 1 || true
}

if [[ ! -f "$PID_FILE" || ! -f "$PORT_FILE" ]]; then
  echo "未发现可清理的 Allure 本地服务。"
  exit 0
fi

PID="$(cat "$PID_FILE" 2>/dev/null || true)"
PORT="$(cat "$PORT_FILE" 2>/dev/null || true)"
LISTENING_PID=""

if [[ -n "$PORT" ]]; then
  LISTENING_PID="$(tracked_pid_for_port "$PORT")"
fi

if [[ -n "$PID" && "$LISTENING_PID" == "$PID" ]]; then
  kill "$PID" >/dev/null 2>&1 || true
  sleep 1
  kill -9 "$PID" >/dev/null 2>&1 || true
  echo "已停止 Allure 本地服务: pid=$PID port=$PORT"
else
  echo "未发现运行中的受管 Allure 服务，清理记录文件。"
fi

rm -f "$PID_FILE" "$PORT_FILE"
