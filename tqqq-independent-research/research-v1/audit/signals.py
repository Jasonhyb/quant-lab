"""Calendar and signal audit. Compute from explicit prior-close slices only."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from reconcile import ASSETS, read_frame, recompute


def signal(code, history):
    prefix, integers = code[0], list(map(int, code[1:].split("_")))
    gate = 1.0
    if prefix in {"T", "C"}:
        window = integers[0]
        assert len(history) >= window
        gate = float(history[-1] > math.fsum(history[-window:]) / window)
    if prefix == "T":
        return gate
    if prefix == "V":
        window, annual_pct = integers
    else:
        assert prefix == "C"
        window, annual_pct = integers[1], 40
    assert len(history) >= window + 1
    returns = [b / a - 1 for a, b in zip(history[-(window + 1):-1], history[-window:])]
    mean = math.fsum(returns) / window
    sigma = math.sqrt(252 * math.fsum((x - mean)**2 for x in returns) / (window - 1))
    return gate * min(1, annual_pct / (300 * sigma)) if sigma > 0 else gate


def independent_targets(code, prices, eval_dates):
    rows = pd.DataFrame(np.nan, index=eval_dates, columns=ASSETS)
    # Does not depend on target file, pandas resampling, .shift(), rolling() or the signal engine.
    last_month = None
    for date in eval_dates:
        key = (date.year, date.month)
        if key != last_month:
            ix = prices.index.get_loc(date)
            history = prices.QQQ.iloc[:ix].dropna().to_numpy(float)
            assert ix and prices.QQQ.iloc[ix - 1] == history[-1]
            risk = signal(code, history)
            rows.loc[date] = [risk, 0.0, 1.0 - risk]
            last_month = key
    return rows


def main():
    prices = read_frame("data/prices.csv")
    selected = read_frame("results/selected_target.csv")[ASSETS]
    decision = json.loads(Path("results/selection.json").read_text())
    winner = decision["winner"]
    expected = independent_targets(winner, prices, selected.index)
    assert expected.isna().equals(selected.isna())
    signal_err = float((expected - selected).abs().max().max())
    assert signal_err < 1e-9
    dev = prices.loc["2011":"2017", ASSETS]
    assert dev.notna().all().all()
    codes = ["T126", "T200", "T252", "V21_25", "V63_25", "V21_40", "V63_40",
             "C126_21", "C126_63", "C200_21", "C200_63"]
    candidates = {}
    for code in codes:
        target = independent_targets(code, prices, dev.index)
        path = recompute(dev, target, .0005)
        nav = np.r_[1, path.nav.to_numpy()]
        dd = float(1 - (nav / np.maximum.accumulate(nav)).min())
        candidates[code] = {"net_wealth": float(nav[-1]), "drawdown": dd,
                            "qualified": dd <= .45}
    eligible = sorted(k for k, v in candidates.items() if v["qualified"])
    picked = (max(eligible, key=lambda k: candidates[k]["net_wealth"]) if eligible
              else min(sorted(candidates), key=lambda k: candidates[k]["drawdown"]))
    summary = {"winner": picked, "selection_matches": picked == winner,
               "full_orders": int(expected.TQQQ.count()),
               "full_order_schedule_matches": True, "max_abs_weight_error": signal_err,
               "development_independent": candidates}
    Path("audit/selection-audit.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "development_independent"}))
    assert picked == winner


if __name__ == "__main__":
    main()
