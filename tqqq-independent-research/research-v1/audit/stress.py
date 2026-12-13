"""Independently check the registered execution, cost, and static-match controls."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from signals import independent_targets
from reconcile import ASSETS, read_frame, recompute


def main():
    prices = read_frame("data/prices.csv")
    decision = json.loads(Path("results/selection.json").read_text())
    name = decision["winner"]
    dev = prices.loc["2011":"2017", ASSETS]
    target_dev = independent_targets(name, prices, dev.index)
    m = float(recompute(dev, target_dev, .0005).w.mean())
    assert abs(m - decision["match_weight"]) < 1e-9
    prices_oos = prices.loc["2018":"2025", ASSETS]
    active = independent_targets(name, prices, prices_oos.index)
    passive = active.copy()
    passive.loc[active.TQQQ.notna(), :] = [m, 0., 1. - m]
    qqq = active.copy()
    qqq.iloc[:, :] = np.nan
    qqq.iloc[0] = [0., 1., 0.]
    targets = {name: active, "MATCH": passive, "QQQ": qqq}
    reported = pd.read_csv("results/summary.csv")
    rows = reported[(reported.period == "holdout") & reported.name.isin(targets)]
    assert len(rows) == 12
    years = (prices_oos.index[-1] - prices_oos.index[0]).days / 365.2425
    errors = {}
    for row in rows.itertuples():
        orders = targets[row.name]
        if row.delay:
            assert row.delay == 1
            delayed = orders.copy()
            delayed.iloc[1:, :] = orders.iloc[:-1, :].to_numpy()
            delayed.iloc[0, :] = np.nan
            orders = delayed
        path = recompute(prices_oos, orders, row.bp / 10000)
        nav = np.r_[1., path.nav.to_numpy()]
        independent = dict(cagr=nav[-1]**(1 / years) - 1,
                           mdd=1. - (nav / np.maximum.accumulate(nav)).min(),
                           turn_pa=path.turn.sum() / years)
        for key, val in independent.items():
            errors[key] = max(errors.get(key, 0), float(abs(getattr(row, key) - val)))
    assert all(v < 1e-9 for v in errors.values())
    report = {"match_weight_independent": m, "holdout_scenarios_checked": len(rows),
              "max_absolute_error": errors, "passed": True}
    Path("audit/stress-audit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
