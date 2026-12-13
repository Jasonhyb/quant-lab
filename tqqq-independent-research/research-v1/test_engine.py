"""Run directly with python test_engine.py. Uses fictitious prices only."""
import numpy as np
import pandas as pd
from engine import ASSETS, simulate


def frame(values):
    return pd.DataFrame(values, columns=ASSETS,
                        index=pd.date_range("2024-01-02", periods=len(values), freq="B"))


def check():
    none = [np.nan] * 3
    # Day 0 initial entry. Day 1 first sleeve doubles, allocation drifts.
    # Day 2 switch entirely to BIL (all old sleeves sold).
    prices = frame([[1, 1, 1], [2, 1, 1], [2, 1, 1], [1, 2, 1.1]])
    trades = frame([[.5, .5, 0], none, [0, 0, 1], none])
    for c in (0.0, .001, .2):
        result = simulate(prices, trades, c)
        after_entry = 1 / (1 + c)
        after_switch = (1 - c) / (1 + c)
        expected = np.array([after_entry, 1.5, after_switch, 1.1])
        np.testing.assert_allclose(result.ret + 1, expected)
        np.testing.assert_allclose(result.turn, [after_entry, 0, 1 + after_switch, 0])
        np.testing.assert_allclose(result.w, [.5, 2 / 3, 0, 0])

    # Repeat same target at flat prices: no trades after initial purchase.
    flat = frame([[1, 1, 1]] * 3)
    repeated = frame([none, [.2, .3, .5], [.2, .3, .5]])
    result = simulate(flat, repeated, .005)
    np.testing.assert_allclose(result.turn, [0, 1 / 1.005, 0], atol=1e-14)
    np.testing.assert_allclose(result.ret, [0, 1 / 1.005 - 1, 0], atol=1e-14)
    for invalid in ([1, 0, np.nan], [.2, .3, .4], [1, -.1, .1]):
        try:
            simulate(flat, frame([none, invalid, none]), .001)
        except ValueError:
            pass
        else:
            raise AssertionError("Accepted invalid allocation")

    # Independent wealth in shares and dollars. Solve the post-order cash
    # identity by interval bisection instead of engine's piecewise method.
    rng = np.random.default_rng(9724)
    size = 300
    px = np.exp(np.cumsum(rng.normal(0, .035, (size, 3)), axis=0))
    orders = rng.dirichlet(np.ones(3), size)
    orders[::4] = np.nan
    orders[1::11] = [1, 0, 0]
    for cost in (.001, .05):
        shares = np.zeros(3)
        cash, previous = 1.0, 1.0
        rows = []
        for p, order in zip(px, orders):
            before = cash + sum(shares * p)
            traded = 0.0
            if np.isfinite(order).all():
                lo, hi = 0.0, before
                for _ in range(55):
                    mid = (lo + hi) / 2
                    fee = cost * sum(abs(mid * order / p - shares) * p)
                    if mid + fee > before:
                        hi = mid
                    else:
                        lo = mid
                quantities = mid * order / p
                traded = sum(abs(quantities - shares) * p)
                cash = before - traded * cost - sum(quantities * p)
                shares = quantities
            value = cash + sum(shares * p)
            rows.append([value / previous - 1, traded / before, shares[0] * p[0] / value])
            previous = value
        actual = simulate(frame(px), frame(orders), cost)
        np.testing.assert_allclose(actual[["ret", "turn", "w"]], rows, atol=3e-14, rtol=1e-12)


if __name__ == "__main__":
    check()
    print("PASS: analytic entry, drift, switch, timing, idle cash, input checks and independent 300-day share ledger.")
