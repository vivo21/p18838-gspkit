#!/usr/bin/env bash
# gspkit 验收器入口。
# 用法: ./run.sh [候选工程目录，默认 ./workspace]
# 连接参数通过环境变量给出：GSP_DB_HOST/GSP_DB_PORT/GSP_DB_USER/GSP_DB_PASSWORD，
# 测试库基名可选 GSP_VERIFY_DB_NAME（默认 gspkit_verify，pytest 会建 test_<name>）。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
CANDIDATE="${1:-$ROOT/workspace}"

export GSP_DB_HOST="${GSP_DB_HOST:-127.0.0.1}"
export GSP_DB_PORT="${GSP_DB_PORT:-5433}"
export GSP_DB_USER="${GSP_DB_USER:-postgres}"
export GSP_VERIFY_DB_NAME="${GSP_VERIFY_DB_NAME:-gspkit_verify}"

exec python "$ROOT/verifier/run_verifier.py" --candidate "$CANDIDATE"
