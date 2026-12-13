#!/usr/bin/env bash
# Run in an extracted working copy. No downloads or service credentials.
set -eu
cd "$(dirname "$0")"
export MPLCONFIGDIR="${TMPDIR:-/tmp}/tqqq-mpl-cache" XDG_CACHE_HOME="${TMPDIR:-/tmp}/tqqq-render-cache"
export MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1
python data/build_prices.py
python data/audit.py
python data/build_sensitivity.py
python test_engine.py
python audit/reconcile.py --self-test
python audit/test_signals.py
python study.py
python diagnostics.py
python attribution.py
python execution_sensitivity.py
python audit/reconcile.py --fee-bps 5
python audit/signals.py
python audit/stress.py
python audit/volume.py
python study.py --prices data/prices_sensitivity.csv --output results/data_sensitivity
python figure.py
python verdict.py
