"""Independent execution scenario. Model research-stage cash accounts only."""
from pathlib import Path

import numpy as np
import pandas as pd

from check_history import ROOT, OUT, read_dated


def staged(quotes, goals, fee=.0005):
    """Sell pre-sized shares on schedule. Invest net cash next close using fixed dollars."""
    px = quotes.to_numpy()
    assert np.isfinite(px).all() and (px > 0).all()
    weights = goals.to_numpy()
    n = px.shape[1]
    holdings = np.zeros(n)
    cash = previous = 100000.
    buy_dollars = np.zeros(n)
    rows = []
    for t, day in enumerate(quotes.index):
        price = px[t]
        before = cash + holdings @ price
        goal = weights[t]
        signal = not np.isnan(goal).all()
        if signal:
            assert np.isclose(goal.sum(), 1) and (goal >= 0).all()
        sell_units = np.zeros(n)
        if t == 0:
            assert signal
            buy_dollars = cash / (1 + fee) * goal
        elif signal:
            prior_mark = holdings * px[t - 1]
            assert abs(prior_mark.sum() + cash - previous) <= 1e-9 * previous
            # Shares determined while observing only t-1 marks; proceeds unguaranteed.
            sell_units = np.maximum(0., prior_mark - previous * goal) / px[t - 1]
            sell_units = np.minimum(sell_units, holdings)
        sale = sell_units @ price
        purchased = buy_dollars.sum()
        if (1 + fee) * purchased > cash + 1e-9 * before:
            raise ValueError("Purchases depend on unsettled proceeds")
        holdings -= sell_units
        holdings += buy_dollars / price
        cash += (1 - fee) * sale - (1 + fee) * purchased
        assert cash >= -1e-9 * before and holdings.min() >= -1e-12, day
        if abs(cash) < 1e-12 * before:
            cash = 0.
        nav = cash + holdings @ price
        buy_dollars = np.zeros(n)
        if signal and t > 0 and cash > 0:
            need = np.maximum(0., nav * goal - holdings * price)
            if need.sum() > 0:
                buy_dollars = cash / (1 + fee) * (need / need.sum())
        rows.append(dict(Date=day, ret=nav / previous - 1, nav=nav,
                         turn=(sale + purchased) / before, cash_pct=cash / nav,
                         sell=sale, buy=purchased))
        previous = nav
    return pd.DataFrame(rows).set_index("Date")


def fixture():
    idx = pd.date_range("2002-01-01", periods=4)
    px = pd.DataFrame([[1, 1], [1, 1], [1, 2], [1, 4]], index=idx)
    goals = pd.DataFrame([[1, 0], [0, 1], [np.nan]*2, [np.nan]*2], index=idx)
    path = staged(px, goals, 0)
    np.testing.assert_allclose(path.nav, [100000, 100000, 100000, 200000])
    np.testing.assert_allclose(path.cash_pct, [0, 1, 0, 0])
    with_fee = staged(px, goals)
    assert np.isclose(with_fee.nav.iloc[2]/1e5, (1-.0005)/(1+.0005)**2)
    print("Staged cash, buy/sell fee, foregone overnight return fixture passed.")


def stage_paths(winner):
    prices = read_dated(ROOT / "data/prices_through_2025.csv")
    with np.load(OUT / "base.npz", allow_pickle=False) as z:
        names = z["names"].astype(str).tolist()
        dates = pd.DatetimeIndex(pd.to_datetime(z["dates"].astype(str)))
        assets = z["assets"].astype(str).tolist()
        orders, returns = z["orders"], z["ret"]
    prices = prices.loc[dates, assets]
    years = (dates[-1] - dates[0]).days/365.2425
    records = []
    series = []
    for code in dict.fromkeys([winner, "BtrendGoldM", "V21M", "BgoldFixM", "TmaM", "QLD"]):
        ix = names.index(code)
        targets = pd.DataFrame(orders[:, ix], index=dates, columns=assets)
        path = staged(prices, targets)
        series.append(path.reset_index().assign(name=code))
        base = np.r_[1., np.cumprod(1+returns[:,ix])]
        staged_nav = np.r_[1., path.nav.to_numpy()/1e5]
        def dd(nav):
            return float(1 - np.min(nav/np.maximum.accumulate(nav)))
        rows = dict(name=code, base_cagr=base[-1]**(1/years)-1,
                    staged_cagr=staged_nav[-1]**(1/years)-1, base_dd=dd(base),
                    staged_dd=dd(staged_nav), average_cash=path.cash_pct.mean(),
                    peak_cash=path.cash_pct.max(), sessions_cash_gt_1pct=int((path.cash_pct > .01).sum()),
                    staged_turn_pa=path.turn.sum()/years)
        records.append(rows)
    out = pd.DataFrame(records)
    out.to_csv(ROOT / "audit/staged_execution.csv", index=False)
    pd.concat(series).to_csv(ROOT / "audit/staged_paths.csv.gz", index=False, compression={"method":"gzip","mtime":0})
    print(out.to_string(index=False))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", nargs="?")
    args = parser.parse_args()
    fixture()
    if args.candidate:
        stage_paths(args.candidate)
