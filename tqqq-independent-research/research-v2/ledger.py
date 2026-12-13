"""Batched long-only ETF accounting on a common close-to-close calendar."""

import numpy as np


def _allocate(pre, target, cost):
    """Solve each strategy's net-wealth fraction and traded-notional fraction."""
    if cost == 0:
        return np.ones(len(pre)), np.abs(target - pre).sum(axis=1)

    # f(x)=x+c*sum_i |x*t_i - p_i|-1 is increasing, convex and piecewise
    # linear. From the right endpoint its tangent root reaches a new
    # segment or the exact solution; at most one kink per asset.
    fraction = np.ones(len(pre))
    for _ in range(target.shape[1] + 3):
        change = fraction[:, None] * target - pre
        turnover = np.abs(change).sum(axis=1)
        residual = fraction + cost * turnover - 1
        if np.max(np.abs(residual)) <= 2e-15:
            return fraction, turnover
        slope = 1 + cost * (np.sign(change) * target).sum(axis=1)
        fraction -= residual / slope
    raise ArithmeticError("Post-trade budget solver did not converge")


def simulate(prices, orders, cost):
    """Return daily net returns, two-sided turnover and post-close weights.

    prices[T,A]: positive, finite total-return close levels in common currency.
    orders[T,S,A]: desired post-cost weights at this close, or all NaN for
    that strategy on no-order dates. Caller supplies lagged execution schedule.
    cost: commission/slippage as a fraction per dollar bought or sold.
    All S accounts start with unit initial cash, paying initial entry costs.
    Residual uninvested cash earns zero. End-of-period NAV is marked to market.
    """
    prices = np.asarray(prices, dtype=float)
    orders = np.asarray(orders, dtype=float)
    if prices.ndim != 2 or orders.ndim != 3:
        raise ValueError("Expected prices[T,A] and orders[T,S,A]")
    n_dates, n_assets = prices.shape
    if orders.shape[0] != n_dates or orders.shape[2] != n_assets or min(orders.shape) < 1:
        raise ValueError("Empty inputs or inconsistent price/order shapes")
    if not np.isscalar(cost) or not np.isfinite(cost) or not 0 <= cost < 1:
        raise ValueError("Expected one-way cost fraction in [0,1)")
    if not np.isfinite(prices).all() or (prices <= 0).any():
        raise ValueError("Close levels must be finite and positive")
    n_strategies = orders.shape[1]
    moves = np.ones_like(prices)
    moves[1:] = prices[1:] / prices[:-1]
    rets = np.empty((n_dates, n_strategies))
    turnover = np.zeros_like(rets)
    weights = np.empty_like(orders)
    previous = np.zeros((n_strategies, n_assets))
    idle_cash = np.ones(n_strategies)

    for i in range(n_dates):
        marked = previous * moves[i]
        gross = marked.sum(axis=1) + idle_cash
        post = marked / gross[:, None]
        order = orders[i]
        trade = ~np.isnan(order).all(axis=1)
        if trade.any():
            target = order[trade]
            sums = target.sum(axis=1)
            if (not np.isfinite(target).all() or (target < 0).any()
                    or (np.abs(sums - 1) > 1e-12).any()):
                raise ValueError(f"Invalid fully-invested allocation at row {i}")
            target = target / sums[:, None]
            fraction, turnover[i, trade] = _allocate(post[trade], target, cost)
            gross[trade] *= fraction
            post[trade] = target
            idle_cash[trade] = 0
        rets[i] = gross - 1
        weights[i] = post
        previous = post

    return rets, turnover, weights
