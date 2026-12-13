"""Independent holdings ledger for daily close-to-close total-return price indices."""
import numpy as np
import pandas as pd


def after_fee(marked, before, allocation, rate):
    # Solve post + rate * sum(abs(post * target - holding)) == before.
    # The equation is linear within each interval of fixed buy/sell signs.
    active = allocation > 0
    switches = marked[active] / allocation[active]
    boundaries = np.unique(np.r_[0., switches[(switches > 0) & (switches < before)], before])
    for lo, hi in zip(boundaries, boundaries[1:]):
        sign = np.sign(allocation * (.5 * (lo + hi)) - marked)
        solved = (before + rate * sign.dot(marked)) / (1 + rate * sign.dot(allocation))
        if lo - 1e-13 * before <= solved <= hi + 1e-13 * before:
            return solved
    raise ArithmeticError("no nonnegative self-financing solution")


def replay(prices, targets, fee_bps, initial_wealth=1.):
    """NaN across a target row means hold. Unassigned capital remains cash at zero yield."""
    if not prices.index.equals(targets.index) or not prices.columns.equals(targets.columns):
        raise ValueError("Price and target panels must align")
    if not (prices.index.is_unique and prices.index.is_monotonic_increasing):
        raise ValueError("Session axis must be unique and increasing")
    fee = fee_bps / 10000
    if not (0 <= fee < 1 and initial_wealth > 0):
        raise ValueError("Fee or initial wealth out of domain")
    units = np.zeros(len(prices.columns))
    last_nav = cash = initial_wealth
    stats, exposures = [], []
    for dt, px, target in zip(prices.index, prices.to_numpy(float), targets.to_numpy(float)):
        available = np.isfinite(px) & (px > 0)
        if not available[units != 0].all():
            raise ValueError(f"{dt} missing mark for existing holding")
        quotes = np.where(available, px, 1.)
        marked = quotes * units
        before = cash + marked.sum()
        traded = charge = 0.
        if not np.isnan(target).all():
            if (not np.isfinite(target).all() or (target < 0).any() or target.sum() > 1 + 1e-12
                    or not available[target > 0].all()):
                raise ValueError(f"{dt} malformed target")
            after = after_fee(marked, before, target, fee)
            new_units = after * target / quotes
            deals = quotes * (new_units - units)
            traded = np.abs(deals).sum()
            charge = fee * traded
            cash -= deals.sum() + charge
            expected_cash = after * (1 - target.sum())
            assert abs(cash - expected_cash) < 1e-10 * before, (dt, cash, expected_cash)
            units = new_units
        nav = cash + units.dot(quotes)
        stats.append((nav / last_nav - 1, nav, traded / before, charge, cash))
        exposures.append(units * quotes / nav)
        last_nav = nav
    account = pd.DataFrame(stats, index=prices.index, columns=["ret", "nav", "turn", "fee", "cash"])
    weights = pd.DataFrame(exposures, index=prices.index, columns=prices.columns)
    return account, weights


def fixture():
    dates = pd.bdate_range("2001-02-01", periods=6)
    prices = pd.DataFrame(np.ones((6, 10)), index=dates)
    prices.iloc[1:, 0] = 2
    prices.iloc[3:, 3] = 1.5
    targets = pd.DataFrame(np.nan, index=dates, columns=prices.columns)
    targets.iloc[0] = [0.6, 0.4] + [0.] * 8
    targets.iloc[2] = [0., 0., 0., 1.] + [0.] * 6
    targets.iloc[4] = 0
    fee = .0005
    ledger, w = replay(prices, targets, 5)
    np.testing.assert_allclose(ledger.nav.iloc[0], 1 / (1 + fee))
    np.testing.assert_allclose(ledger.ret.iloc[1], .6)
    np.testing.assert_allclose(w.iloc[1,0], .75)
    np.testing.assert_allclose(ledger.turn.iloc[2], 2 / (1 + fee))
    np.testing.assert_allclose(ledger.ret.iloc[3], .5)
    np.testing.assert_allclose(ledger.ret.iloc[4], -fee)
    np.testing.assert_allclose(ledger.cash.iloc[5], ledger.nav.iloc[5])
    assert ledger.ret.iloc[5] == 0
    print("10-asset fixture passed")


if __name__ == "__main__":
    fixture()
