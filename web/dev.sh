#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
  if [[ -n "${FRONTEND_PID}" ]] && kill -0 "${FRONTEND_PID}" 2>/dev/null; then
    kill "${FRONTEND_PID}" 2>/dev/null || true
  fi
  if [[ -n "${BACKEND_PID}" ]] && kill -0 "${BACKEND_PID}" 2>/dev/null; then
    kill "${BACKEND_PID}" 2>/dev/null || true
  fi
}

trap cleanup INT TERM EXIT

cd "${REPO_ROOT}"
echo "启动 FastAPI 后端 (http://127.0.0.1:8000)..."
python3 -m uvicorn web.backend.app:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

echo "启动 Next.js 前端 (http://127.0.0.1:3000)..."
npm --prefix "${SCRIPT_DIR}/frontend" run dev -- --hostname 127.0.0.1 --port 3000 &
FRONTEND_PID=$!

echo "服务已就绪：前端 http://127.0.0.1:3000 | 后端 API http://127.0.0.1:8000/docs"
wait -n "${BACKEND_PID}" "${FRONTEND_PID}"
