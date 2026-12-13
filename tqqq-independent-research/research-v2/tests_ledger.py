"""Synthetic, deterministic account tests; python tests_ledger.py."""
from time import perf_counter

import numpy as np

from ledger import simulate


def share_ledger(px, orders, cost):
    """Independent single-strategy dollar/share account with bisection."""
    cash, last = 1., 1.
    shares = np.zeros(px.shape[1])
    r, turn, weights = [], [], []
    for p, order in zip(px, orders):
        before = cash + shares @ p
        traded = 0.
        if np.isfinite(order).all():
            lo, hi = 0., before
            for _ in range(60):
                net = (lo + hi) / 2
                needed = net + cost * np.abs(net * order - shares * p).sum()
                if needed > before:
                    hi = net
                else:
                    lo = net
            new_shares = net * order / p
            traded = np.abs(new_shares - shares) @ p
            cash = before - new_shares @ p - cost * traded
            shares = new_shares
        wealth = cash + shares @ p
        r.append(wealth / last - 1)
        turn.append(traded / before)
        weights.append(shares * p / wealth)
        last = wealth
    return np.array(r), np.array(turn), np.array(weights)


def check_cases():
    p = np.array([[1,1,1], [2,1,1], [2,1,1], [1,2,1.1]], dtype=float)
    o = np.full((4,3,3), np.nan)
    o[0,0] = [.5,.5,0]
    o[2,0] = [0,0,1]
    o[2,1] = [0,0,1]
    for cost in (0., .001, .3):
        r, t, w = simulate(p, o, cost)
        np.testing.assert_allclose(r[:,0]+1, [1/(1+cost), 1.5, (1-cost)/(1+cost), 1.1])
        np.testing.assert_allclose(t[:,0], [1/(1+cost), 0, 1+(1-cost)/(1+cost), 0])
        np.testing.assert_allclose(w[:,0,0], [.5, 2/3, 0, 0])
        np.testing.assert_allclose(r[:,1]+1, [1, 1, 1/(1+cost), 1.1])
        np.testing.assert_allclose(r[:,2], 0)
        np.testing.assert_allclose(w[:,2,:], 0)
    for broken in ([np.nan, .5, .5], [-.1, .2, .9], [0, .5, .4]):
        bad = o.copy()
        bad[2,0] = broken
        with np.testing.assert_raises(ValueError):
            simulate(p, bad, .001)

    rng = np.random.default_rng(126)
    dates, strategies, assets = 120, 7, 10
    p = np.exp(rng.normal(0,.02,(dates,assets)).cumsum(axis=0))
    o = rng.dirichlet(np.ones(assets), size=(dates,strategies))
    o[:,0] = np.identity(assets)[rng.integers(assets,size=dates)]
    o[rng.random((dates,strategies)) < .8] = np.nan
    for c in (0., .0005, .01, .75):
        r, t, w = simulate(p, o, c)
        for j in range(strategies):
            for main, ref in zip((r[:,j], t[:,j], w[:,j]), share_ledger(p,o[:,j],c)):
                np.testing.assert_allclose(main, ref, rtol=2e-12, atol=2e-13)


def benchmark():
    rng = np.random.default_rng(127)
    dates, strategies, assets = 4000, 200, 10
    p = np.exp(rng.normal(0, .01, (dates,assets)).cumsum(axis=0))
    o = np.full((dates,strategies,assets), np.nan)
    o[::21] = rng.dirichlet(np.ones(assets), (len(o[::21]),strategies))
    start = perf_counter()
    r, t, w = simulate(p, o, .0005)
    elapsed = perf_counter() - start
    assert np.isfinite(r).all() and np.isfinite(t).all() and np.isfinite(w).all()
    print(f"4000 dates x 200 strategies x 10 sleeves, monthly orders: {elapsed:.3f}s")


if __name__ == "__main__":
    check_cases()
    print("PASS: hand cases + input rejection + independent per-share dollar reconciliation.")
    benchmark()
