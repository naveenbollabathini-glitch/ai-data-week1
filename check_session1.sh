#!/usr/bin/env bash
# Session 1 safety net: sets up (if needed), runs the sample twice,
# checks the output is identical, and runs the tests.
# If anything in Session 1 blocks you, run:  bash check_session1.sh
# then paste the output in chat — that is enough to debug from.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  echo "== Creating virtualenv and installing requirements =="
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

cp -n .env.example .env 2>/dev/null || true

echo "== Sample run 1 =="
.venv/bin/python -m src.ingest --sample --output data/issues.parquet
cp data/issues.parquet /tmp/issues-run1.parquet

echo "== Sample run 2 (idempotency: output must be identical) =="
.venv/bin/python -m src.ingest --sample --output data/issues.parquet

.venv/bin/python - <<'PY'
import pandas as pd
first = pd.read_parquet("/tmp/issues-run1.parquet")
second = pd.read_parquet("data/issues.parquet")
pd.testing.assert_frame_equal(first, second)
print(f"PASS: both runs identical, {len(second)} rows, ids={list(second['id'])}")
PY

echo "== Tests (python -m form) =="
.venv/bin/python -m pytest -q

echo "== Tests (plain form — also fixed in v2) =="
.venv/bin/pytest -q

echo "ALL CHECKS PASSED — Session 1 core is working."
