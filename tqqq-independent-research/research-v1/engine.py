"""Daily close-to-close account ledger for long-only total-return ETF sleeves."""
import numpy as np
import pandas as pd

ASSETS = ["TQQQ", "QQQ", "BIL"]


def _execution(pre, target, cost):
    """Return post-cost/pre-cost wealth and traded notional/pre-cost wealth."""
    fraction = 1.0
    # The budget function x + c*sum(|x*t_i-p_i|)-1 is convex, increasing
    # and piecewise linear. Starting from 1, a tangent root moves downward
    # to another segment or to the unique solution.
    for _ in range(len(target) + 3):
        changes = fraction * target - pre
        turnover = np.abs(changes).sum()
        residual = fraction + cost * turnover - 1.0
        if abs(residual) < 2e-15:
            return fraction, turnover
        slope = 1.0 + cost * np.dot(np.sign(changes), target)
        fraction -= residual / slope
    raise ArithmeticError("Trading budget failed to balance")


def simulate(prices, targets, cost):
    """Apply execution-close targets to total-return close levels.

    targets holds desired post-cost weights on trade dates, all NaN otherwise.
    The caller is responsible for lagging decisions to their execution date.
    ret is the net daily account return, turn is dollars traded / pre-trade
    wealth, w is closing TQQQ weight and target is the TQQQ instruction on
    trade dates (NaN otherwise). Initial uninvested cash has zero return.
    """
    if not np.isfinite(cost) or not 0 <= cost < 1:
        raise ValueError("Cost must be a one-way fraction in [0, 1)")
    if not prices.index.equals(targets.index):
        raise ValueError("Price and execution calendars must be identical")
    if len(prices) == 0 or not prices.index.is_unique or not prices.index.is_monotonic_increasing:
        raise ValueError("Expected a nonempty ordered calendar with no duplicates")
    for table in (prices, targets):
        if not table.columns.is_unique or set(table.columns) != set(ASSETS):
            raise ValueError(f"Expected one column per asset in {ASSETS}")
    levels = prices[ASSETS].to_numpy(dtype=float)
    orders = targets[ASSETS].to_numpy(dtype=float)
    if not np.isfinite(levels).all() or (levels <= 0).any():
        raise ValueError("All ETF levels must be finite and positive on the execution calendar")
    rebalance = ~np.isnan(orders).all(axis=1)
    valid_orders = orders[rebalance]
    if (not np.isfinite(valid_orders).all() or (valid_orders < 0).any()
            or not np.allclose(valid_orders.sum(axis=1), 1.0, rtol=0, atol=1e-12)):
        raise ValueError("Each order must be a full, nonnegative allocation summing to one")

    relatives = np.ones_like(levels)
    relatives[1:] = levels[1:] / levels[:-1]
    output = np.empty((len(levels), 4))
    weights = np.zeros(len(ASSETS))
    cash = 1.0
    for i, move in enumerate(relatives):
        marked = weights * move
        gross = cash + marked.sum()
        weights = marked / gross
        fraction, turnover = 1.0, 0.0
        if rebalance[i]:
            target = orders[i] / orders[i].sum()
            fraction, turnover = _execution(weights, target, cost)
            weights = target
            cash = 0.0
        output[i] = gross * fraction - 1.0, turnover, weights[0], orders[i, 0]
    return pd.DataFrame(output, index=prices.index, columns=["ret", "turn", "w", "target"])
