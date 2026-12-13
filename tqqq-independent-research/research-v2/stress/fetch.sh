#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
dest="${1:-inputs}"
mkdir -p "$dest"
fetch() {
  if [[ -f "$dest/$1" ]]; then return; fi
  curl -fLsS --max-time 30 -A 'Mozilla/5.0' "$2" -o "$dest/$1.part"
  mv "$dest/$1.part" "$dest/$1"
}
for fund in QQQ TQQQ; do
  fetch "$fund.json" "https://query2.finance.yahoo.com/v8/finance/chart/$fund?period1=915148800&period2=1767225600&interval=1d&events=div%2Csplits"
done
fetch ny_effr.json 'https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate=1999-01-01&endDate=2025-12-31'
fetch irx_early.json 'https://query2.finance.yahoo.com/v8/finance/chart/%5EIRX?period1=915148800&period2=963273600&interval=1d'
