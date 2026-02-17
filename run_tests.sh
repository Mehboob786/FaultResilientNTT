#!/usr/bin/env bash
set -euo pipefail

PYTHONPATH=. python3 scripts/gen_test_vectors.py
python3 -m pytest -q

make -s all
./bin/test_c_ntt
