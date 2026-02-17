#!/usr/bin/env bash
set -euo pipefail

export MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/matplotlib}"

PYTHONPATH=. python3 scripts/bench_python.py --iterations 2000 --out results/bench_python.csv

make -s all
./bin/bench_ntt 20000 > results/bench_c.csv

python3 scripts/plot_results.py
