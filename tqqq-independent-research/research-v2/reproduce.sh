#!/usr/bin/env bash
# Offline reproduction from the root of a copy of the frozen distribution.
set -euo pipefail
cd "$(dirname "$0")"
export MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="${TMPDIR:-/tmp}/tqqq2-mpl" XDG_CACHE_HOME="${TMPDIR:-/tmp}/tqqq2-cache"
python lit/verify.py
python data/build_prices.py
python data/check_data.py
python data/correct_actions.py
python options/build.py
python tests_ledger.py
python run.py --extra
python inference.py
python information.py
python decision.py
python matching.py
python mechanism.py
python audit/ledger.py
python audit/test_timing.py
python audit/check_history.py
python audit/priority.py
python audit/staged.py BgoldM
python plots.py
(
  cd stress
  sha256sum --check --quiet protocol.sha256
  sha256sum --check --quiet input.sha256
  python run.py
  python check.py
)
python run.py --extra --reserved
python controls.py
python audit/reserved.py
python sleeves.py
python data/reserved_check.py
sha256sum -c --quiet data/reserved_check.sha256
python validate.py
python explorer.py
