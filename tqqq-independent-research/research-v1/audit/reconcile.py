"""Reprice holdings with independent units and a cash-fee identity."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ASSETS = ["TQQQ", "QQQ", "BIL"]


def post_trade_value(wealth, held, target, fee):
    # Net value lies on a linear segment between consecutive buy/sell switches.
    pivots = [0.0, wealth]
    for current, goal in zip(held, target):
        if goal > 0 and 0 < current / goal < wealth:
            pivots.append(current / goal)
    pivots = sorted(set(pivots))
    for lo, hi in zip(pivots, pivots[1:]):
        signs = np.sign((lo + hi) * 0.5 * target - held)
        value = (wealth + fee * signs.dot(held)) / (1.0 + fee * signs.dot(target))
        if lo - 1e-12 * wealth <= value <= hi + 1e-12 * wealth:
            return value
    raise ArithmeticError("No self-financing allocation found")


def recompute(prices, orders, fee):
    """Prices are total-return indices, so units reinvest income frictionlessly."""
    units = np.zeros(len(ASSETS))
    cash = previous = 1.0
    rows = []
    for date, prices_row in prices.iterrows():
        quotes = prices_row.to_numpy(float)
        assert np.all(np.isfinite(quotes) & (quotes > 0)), date
        held = units * quotes
        gross = cash + held.sum()
        desired = orders.loc[date].to_numpy(float)
        turnover = 0.0
        if not np.isnan(desired).all():
            assert np.isfinite(desired).all() and min(desired) >= 0, date
            assert abs(desired.sum() - 1) < 1e-10, date
            after = post_trade_value(gross, held, desired, fee)
            new_units = after * desired / quotes
            traded_dollars = (new_units - units) * quotes
            total_dollars = abs(traded_dollars).sum()
            cash = cash - traded_dollars.sum() - fee * total_dollars
            assert abs(cash) < 5e-12 * gross, (date, cash)
            cash = 0.0
            units = new_units
            turnover = total_dollars / gross
        net = cash + units.dot(quotes)
        rows.append((net / previous - 1, turnover, units[0] * quotes[0] / net, net))
        previous = net
    return pd.DataFrame(rows, index=prices.index, columns=["ret", "turn", "w", "nav"])


def self_test():
    dates = pd.date_range("2001-01-01", periods=5)
    prices = pd.DataFrame([[10, 10, 1], [20, 10, 1], [30, 10, 1], [30, 10, 2], [99, 80, 2]],
                          index=dates, columns=ASSETS)
    targets = pd.DataFrame([[.5, .5, 0], [np.nan]*3, [0, 0, 1],
                            [np.nan]*3, [0, 0, 1]], index=dates, columns=ASSETS)
    fee = .001
    out = recompute(prices, targets, fee)
    assert np.isclose(out.nav.iloc[0], 1 / (1 + fee))
    assert np.isclose(out.w.iloc[1], 2 / 3) and np.isclose(out.ret.iloc[1], .5)
    assert np.isclose(out.nav.iloc[2], 2 * (1 - fee) / (1 + fee)**2)
    assert np.isclose(out.turn.iloc[2], 2 / (1 + fee))
    assert np.isclose(out.ret.iloc[3], 1) and np.isclose(out.turn.iloc[4], 0)


def read_frame(path):
    frame = pd.read_csv(path, index_col=0, parse_dates=[0])
    assert frame.index.is_unique and frame.index.is_monotonic_increasing, path
    return frame


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--prices", default="data/prices.csv")
    parser.add_argument("--orders", default="results/selected_target.csv")
    parser.add_argument("--path", default="results/selected_path.csv")
    parser.add_argument("--fee-bps", type=float)
    parser.add_argument("--out", default="audit/reconciliation.json")
    args = parser.parse_args()
    self_test()
    if args.self_test:
        print("Toy accounting fixtures passed.")
        return
    if args.fee_bps is None:
        parser.error("--fee-bps required")
    orders = read_frame(args.orders)[ASSETS]
    quotes = read_frame(args.prices).loc[orders.index[0]:orders.index[-1], ASSETS]
    reference = read_frame(args.path)
    assert orders.index.equals(quotes.index) and orders.index.equals(reference.index)
    ledger = recompute(quotes, orders, args.fee_bps / 10000)
    errors = {}
    for metric in ["ret", "turn", "w"]:
        assert np.isfinite(reference[metric]).all(), metric
        errors[metric] = float(abs(ledger[metric] - reference[metric]).max())
    reference_nav = (1 + reference.ret).cumprod()
    errors["nav_relative"] = float(abs(ledger.nav / reference_nav - 1).max())
    summary = dict(start=orders.index[0].date().isoformat(), end=orders.index[-1].date().isoformat(),
                   sessions=len(orders), order_rows=int(orders.notna().all(axis=1).sum()),
                   fee_bps=args.fee_bps, max_absolute_error=errors, tolerance=1e-9,
                   passed=all(v < 1e-9 for v in errors.values()))
    Path(args.out).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))
    assert summary["passed"]


if __name__ == "__main__":
    main()
