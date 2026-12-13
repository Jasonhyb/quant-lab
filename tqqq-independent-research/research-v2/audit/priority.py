"""Re-rank all 47 registered observational candidates from trade-level accounting."""
import json
import math

import numpy as np
import pandas as pd

from check_history import ROOT, OUT, read_dated, desired, frequency_days
from ledger import after_fee, replay


def terminal(prices_on_trade, goals, close_last, fee, lag=0):
    units = np.zeros(len(close_last))
    cash = 1.
    for row in np.flatnonzero(np.isfinite(goals[:,0])):
        when = row + lag
        if when >= len(goals):
            break
        px = prices_on_trade[when]
        target = goals[row]
        held = px * units
        available = held.sum() + cash
        net = after_fee(held, available, target, fee)
        units = target * net / px
        cash = 0.
    return units @ close_last + cash


def main():
    closes = read_dated(ROOT / "data/prices_through_2025.csv")
    opens = read_dated(ROOT / "data/open.csv").loc[:'2025']
    with np.load(OUT / "base.npz", allow_pickle=False) as z:
        dates = pd.DatetimeIndex(pd.to_datetime(z["dates"].astype(str)))
        assets, names = [z[k].astype(str).tolist() for k in ("assets","names")]
        orders = z["orders"]
    quotes = closes.loc[dates, assets]
    openings = opens.loc[dates, assets].to_numpy()
    prices = quotes.to_numpy()
    period = (dates[-1]-dates[0]).days / 365.2425
    catalog = pd.read_csv(OUT / "catalog.csv")
    records = []
    for row in catalog.itertuples():
        if row.family == "S" or row.scale != 1:
            continue
        goals = orders[:, names.index(row.name)]
        frame = pd.DataFrame(goals, index=dates, columns=assets)
        path, _ = replay(quotes, frame, 5)
        nav = np.r_[1, path.nav.to_numpy()]
        dd = float(1 - (nav / np.maximum.accumulate(nav)).min())
        tail = int(math.ceil(.05 * len(dates)))
        es = -float(np.sort(path.ret.to_numpy())[:tail].mean())
        vol = float(path.ret.std() * np.sqrt(252))
        turnover = float(path.turn.sum()/period)
        endings = [nav[-1],
                   terminal(prices, goals, prices[-1], .0025),
                   terminal(prices, goals, prices[-1], .0005, lag=1),
                   terminal(openings, goals, prices[-1], .0005)]
        gains = np.power(endings, 1/period)-1
        eligible = dd <= .55 and es <= .07 and vol <= .45 and turnover <= 8
        records.append(dict(name=row.name, base=gains[0], high=gains[1],
                            lag=gains[2], open=gains[3], worst_growth=min(gains),
                            vol=vol, dd=dd, es=es, turn=turnover, ok=eligible))
    independent = pd.DataFrame(records).sort_values(["ok","worst_growth","name"],ascending=[False,False,True]).reset_index(drop=True)
    reported = pd.read_csv(OUT / "priority.csv")
    assert independent.name.equals(reported.name) and independent.ok.equals(reported.ok)
    metric_cols = ["base","high","lag","open","worst_growth","vol","dd","es","turn"]
    diffs = abs(independent[metric_cols] - reported[metric_cols]).max()
    assert diffs.max() < 1e-8
    winner = independent.loc[independent.ok, "name"].iloc[0]
    assert winner == json.loads((OUT / "lock.json").read_text())["priority"]
    assert winner == "BgoldM"
    independent.to_csv(ROOT / "audit/priority_recalculated.csv", index=False)
    signal_errors = {}
    for name in [winner, "BtrendGoldM", "BgoldFixM"]:
        expected = pd.DataFrame(np.nan,index=dates,columns=assets)
        for day in frequency_days(dates, "M"):
            if name == "BgoldFixM":
                w = .7
            else:
                spec = "TmaM" if name == "BtrendGoldM" else "V21M"
                w = desired(spec, day, closes, None)["TQQQ"]
            gold = (1-w) * (.5 if name == "BtrendGoldM" else 1)
            expected.loc[day] = 0.
            expected.loc[day, ["TQQQ","GLD","BIL"]] = [w,gold,1-w-gold]
        recorded = orders[:, names.index(name)]
        np.testing.assert_allclose(expected,recorded,rtol=0,atol=1e-8,equal_nan=True)
        signal_errors[name] = float(np.nanmax(np.abs(expected.to_numpy() - recorded)))
    result = dict(total=len(independent), eligible=int(independent.ok.sum()), winner=winner,
                  max_abs_metric_errors=diffs.to_dict(), max_abs_signal_errors=signal_errors)
    (ROOT / "audit/priority_audit.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
