#!/usr/bin/env bash
# SDD §6 測試案例自動化執行。
# 使用方式：自 repo root 執行 bash v1/tests/run_tests.sh

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
V1_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(cd "$V1_DIR/.." && pwd)"
cd "$REPO_ROOT"

echo "Installing test deps..."
python3 -m pip install -q -r "$V1_DIR/requirements.txt"

echo "Running SDD compliance tests..."
python3 -m pytest "$V1_DIR/tests/test_sdd_compliance.py" -v
echo "Done."
