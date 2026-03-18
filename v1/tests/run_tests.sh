#!/usr/bin/env bash
# SDD §6 測試案例自動化執行。
# 使用方式：
# - 從 repo root: bash v1/tests/run_tests.sh
# - 或從 v1/tests: ./run_tests.sh

set -e
cd "$(dirname "$0")"

echo " Installing test deps..."
python3 -m pip install -q -r ../requirements.txt

echo " Running SDD compliance tests..."
python3 -m pytest test_sdd_compliance.py -v
echo " Done."
