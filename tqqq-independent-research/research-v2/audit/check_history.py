"""Independent historical checks; use only the archived pre-2026 market panel."""
from pathlib import Path
import math

import numpy as np
import pandas as pd
from ledger import replay

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out/history"
CORE = ["V21M", "V21W", "IcurveW", "XcreditW", "AgoldW", "LmixW"]
SELECTORS = ["dyn40", "sta40", "vol40"]


def read_dated(file):
    data = pd.read_csv(file, parse_dates=["Date"], index_col="Date")
    if data.index.has_duplicates or not data.index.is_monotonic_increasing:
        raise ValueError(f"session index is invalid in {file}")
    return data


def frequency_days(index, name):
    keys = list(zip(index.year, index.month)) if name.endswith("M") else [
        tuple(dt.isocalendar()[:2]) for dt in index]
    return [day for i, day in enumerate(index) if not i or keys[i] != keys[i - 1]]


def desired(name, date, prices, options):
    """No rolling data from or beyond execution date enter the target."""
    scale = .7 if name.endswith("_x70") else 1.
    name = name.removesuffix("_x70")
    if name.startswith("BAL_"):
        target = pd.Series(0., index=prices.columns)
        w = int(name.split("_")[1]) / 100.
        target["TQQQ"] = w
        target["GLD"] = target["IEF"] = (1 - w) / 2
        return target
    i = prices.index.get_loc(date)
    q = prices.QQQ.iloc[i-22:i].to_numpy()
    qret = [b / a - 1 for a, b in zip(q, q[1:])]
    avg = math.fsum(qret) / len(qret)
    vol = math.sqrt(252. * math.fsum((r - avg)**2 for r in qret) / (len(qret) - 1))
    v = min(1., .4/(3 * vol)) if vol > 0 else 1.
    fallback = "BIL"
    if name == "IcurveW":
        # Search backwards from t-2 for at most three previous sessions.
        vals = []
        for col in ("VIX", "VIX3M"):
            available = np.nan
            for j in range(i-2, i-6, -1):
                day = prices.index[j]
                if col == "VIX3M" and day < pd.Timestamp("2013-11-01"):
                    continue
                if day in options.index and pd.notna(options.loc[day, col]):
                    available = options.loc[day, col]
                    break
            vals.append(available)
        if all(math.isfinite(val) for val in vals) and vals[0] > vals[1]:
            v *= .35
    if name == "XcreditW":
        old = prices.iloc[i-64]
        new = prices.iloc[i-1]
        if new.HYG / new.LQD <= old.HYG / old.LQD:
            v *= .35
    if name == "PbuyW":
        peak = prices.QQQ.iloc[i-126:i].max()
        dd = 1 - prices.QQQ.iloc[i-1] / peak
        v = .5 + .5 * min(1., dd / .2)
    if name == "TmaM":
        sma = math.fsum(prices.QQQ.iloc[i-200:i]) / 200
        if prices.QQQ.iloc[i-1] <= sma:
            v *= .35
    if name == "AbondW":
        fallback = "IEF"
    if name == "AgoldW":
        fallback = "GLD"
    target = pd.Series(0., index=prices.columns)
    if name == "LmixW":
        leverage = 3 * v
        lo, hi = math.floor(leverage), math.ceil(leverage)
        ladder = ["BIL", "QQQ", "QLD", "TQQQ"]
        if lo == hi:
            target[ladder[lo]] = 1.
        else:
            target[ladder[lo]], target[ladder[hi]] = hi - leverage, leverage - lo
    else:
        target["TQQQ"], target[fallback] = v, 1 - v
    if name == "AbalW":
        target["BIL"] = 0
        target["IEF"] = target["GLD"] = (1 - v) / 2
    target *= scale
    target["BIL"] += 1 - scale
    return target


def check_rankings(market, options, dates, names, assetlist, orders):
    train_ret = read_dated(OUT / "training.csv.gz")
    train_vol = read_dated(OUT / "trades.csv.gz")
    assert train_ret.index.equals(train_vol.index) and train_ret.columns.equals(train_vol.columns)
    catalog = pd.read_csv(OUT / "catalog.csv").set_index("name")
    selections = pd.read_csv(OUT / "choices.csv").set_index(["year", "selector"])
    rows = []
    for year in range(2018, 2026):
        r = train_ret.loc[:str(year - 1)]
        turn = train_vol.loc[r.index]
        assert r.index[0].year == 2011 and r.index[-1].year == year-1
        horizon = (r.index[-1] - r.index[0]).days / 365.2425
        namesort = sorted(r.columns)
        stats = {}
        for code in namesort:
            x = r[code].to_numpy()
            stats[code] = {"growth": math.fsum(math.log1p(v) for v in x)/len(x),
                           "vol": np.std(x, ddof=1) * np.sqrt(252),
                           "turn": turn[code].sum() / horizon}
        for selector in SELECTORS:
            if selector == "dyn40":
                pool = [k for k in namesort if catalog.loc[k, "family"] not in {"S", "B"}]
            elif selector == "vol40":
                pool = [k for k in namesort if catalog.loc[k, "family"] == "V"]
            else:
                pool = [k for k in namesort if catalog.loc[k, "family"] == "S"]
            eligible = [k for k in pool if stats[k]["vol"] <= .4 and stats[k]["turn"] <= 6]
            choice = (max(eligible, key=lambda k: stats[k]["growth"]) if eligible
                      else min(pool, key=lambda k: stats[k]["vol"]))
            saved = selections.loc[year, selector]["chosen"]
            # Compare saved selectors with the constituent rule, excluding each
            # January forced-order row. Annual cold starts use a fresh signal.
            sessions = dates[dates.year == year]
            compare = dates.get_indexer(sessions[1:])
            rule_o = orders[compare, names.index(saved), :]
            selector_o = orders[compare, names.index(selector), :]
            np.testing.assert_allclose(selector_o, rule_o, rtol=0, atol=1e-8, equal_nan=True)
            y0 = dates.get_loc(sessions[0])
            forced = orders[y0, names.index(selector)]
            assert np.isfinite(forced).all() and np.isclose(forced.sum(), 1)
            # Rebuild all actual 40%-selector targets, including the forced
            # annual close, independently of the stored constituent orders.
            rule = saved.removesuffix("_x70")
            known = rule in {*CORE, "AbondW", "AbalW", "PbuyW", "TmaM"} or rule.startswith("BAL_")
            assert known, saved
            frame = pd.DataFrame(np.nan, index=sessions, columns=assetlist)
            flag = "M" if rule.startswith("BAL_") else rule
            for day in frequency_days(sessions, flag):
                frame.loc[day] = desired(saved, day, market, options)
            recorded_orders = orders[dates.get_indexer(sessions), names.index(selector)]
            np.testing.assert_allclose(frame, recorded_orders, rtol=0, atol=1e-8, equal_nan=True)
            rows.append({"year":year, "selector":selector, "pool":len(pool), "eligible":len(eligible),
                         "calculated":choice, "recorded":saved, "matches":choice == saved,
                         "signal_rows":int(frame.notna().all(axis=1).sum()),
                         "signal_max_abs_error":float(np.nanmax(abs(frame.to_numpy() - recorded_orders)))})
    frame = pd.DataFrame(rows)
    frame.to_csv(ROOT / "audit/ranking.csv", index=False)
    return frame


def main():
    market = read_dated(ROOT / "data/prices_through_2025.csv")
    options = read_dated(ROOT / "options/options.csv").loc[:'2025']
    with np.load(OUT / "base.npz", allow_pickle=False) as saved:
        names, assets = saved["names"].astype(str).tolist(), saved["assets"].astype(str).tolist()
        dates = pd.DatetimeIndex(pd.to_datetime(saved["dates"].astype(str)))
        orders, base_ret, base_turn = saved["orders"], saved["ret"], saved["turn"]
    assert dates.equals(market.loc["2018":"2025"].index)
    market = market[assets]
    prices = market.loc[dates]
    rows = []
    for name in [*CORE, *SELECTORS]:
        i = names.index(name)
        expected = pd.DataFrame(orders[:, i, :], index=dates, columns=assets)
        ncomp, sigerr = 0, None
        if name in CORE:
            independent = pd.DataFrame(np.nan, index=dates, columns=assets)
            for date in frequency_days(dates, name):
                independent.loc[date] = desired(name, date, market, options)
            mask = independent.notna()
            assert mask.equals(expected.notna()), f"{name} order schedule mismatch"
            sigerr = float((independent - expected).abs().max().max())
            ncomp = int(mask.all(axis=1).sum())
            assert sigerr < 1e-8, (name, sigerr)
        ledger, _ = replay(prices, expected, 5.)
        rerr = float(np.abs(ledger.ret - base_ret[:,i]).max())
        terr = float(np.abs(ledger.turn - base_turn[:,i]).max())
        naverr = float(np.abs(ledger.nav / np.cumprod(1 + base_ret[:,i]) - 1).max())
        rows.append(dict(name=name, signal_rows=ncomp, signal_max_abs_error=sigerr,
                         ret_max_abs_error=rerr, turn_max_abs_error=terr,
                         nav_max_relative_error=naverr))
        assert max(rerr, terr, naverr) < 1e-8, rows[-1]
    pd.DataFrame(rows).to_csv(ROOT / "audit/history_paths.csv", index=False)
    choices = check_rankings(market, options, dates, names, assets, orders)
    print(pd.DataFrame(rows).to_string(index=False))
    unmatched = choices[~choices.matches]
    print(f"{len(choices)-len(unmatched)} of {len(choices)} annual choices match.")
    if len(unmatched):
        print(unmatched.to_string(index=False))
        raise AssertionError("Annual selector mismatch")


if __name__ == "__main__":
    main()
