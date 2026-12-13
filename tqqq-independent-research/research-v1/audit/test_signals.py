"""Causality and rebalancing-calendar fixtures using constructed price indices."""
import numpy as np
import pandas as pd
from signals import independent_targets


def main():
    pre = pd.bdate_range("2008-01-01", "2009-12-31")
    # Controlled test calendar makes the first January session fall on the 4th.
    evaluation = pd.bdate_range("2010-01-04", "2010-02-05")
    dates = pre.append(evaluation)
    n = np.arange(len(dates))
    prices = pd.DataFrame({"QQQ": 100 + n * .1 + np.sin(n)}, index=dates)
    changed = prices.copy()
    changed.loc[evaluation, "QQQ"] = np.linspace(80, 60, len(evaluation))
    for code in ("T252", "V63_25", "C200_21"):
        before = independent_targets(code, prices, evaluation)
        revised = independent_targets(code, changed, evaluation)
        assert before.TQQQ.dropna().index.tolist() == [evaluation[0], pd.Timestamp("2010-02-01")]
        assert before.loc[evaluation[0]].equals(revised.loc[evaluation[0]])
        assert before.loc["2010-02-01", "TQQQ"] != revised.loc["2010-02-01", "TQQQ"]
    print("Calendar, change-at-execution and subsequent signal response fixtures passed.")


if __name__ == "__main__":
    main()
