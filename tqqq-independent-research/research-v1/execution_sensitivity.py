"""Exploratory staged orders in a USD 100,000 account; run after study.py."""
import json

import numpy as np
import pandas as pd

from data.build_prices import chart, market_dates
from study import ASSETS, OUT, orders, signals, stats


def quotes_and_distributions(index):
    quotes, dividends = {}, {}
    for a in ASSETS:
        bars, events = chart(a)
        quotes[a] = bars.close.reindex(index)
        distributions = pd.Series(0., index=index)
        for event in events.get("dividends", {}).values():
            date = market_dates([event["date"]])[0]
            if date in index:
                distributions.loc[date] += event["amount"]
        dividends[a] = distributions
    quotes = pd.DataFrame(quotes, index=index)
    assert quotes.notna().all().all()
    return quotes, pd.DataFrame(dividends, index=index)


def staged(q, dividends, instructions, cost):
    """Holdings measured in split-normalized shares, trades in shares or dollars."""
    cash, last_value = 1e5, 1e5
    shares = np.zeros(3)
    pending = np.zeros(3)
    last_price = None
    records = []
    for date, price, div, target in zip(q.index, q.to_numpy(), dividends.to_numpy(),
                                        instructions.to_numpy()):
        scheduled = np.isfinite(target).all()
        # Ex-date entitlement belongs to shares held before today's trades.
        credit = shares * div
        before = cash + (shares * price + credit).sum()
        share_order = np.zeros(3)
        if scheduled and last_price is not None:
            assert pending.sum() == 0
            prev_positions = shares * last_price
            sale = np.maximum(0., prev_positions - target * last_value)
            share_order = np.minimum(shares, sale / last_price)
        sold = share_order @ price
        cash += sold * (1 - cost)
        shares -= share_order
        if scheduled and last_price is None:
            # Fully funded first order has no settlement delay.
            pending = target * cash / (1 + cost)
        bought = pending.sum()
        shares += pending / price
        cash -= bought * (1 + cost)
        # Automatic distribution reinvestment at ex-date close, zero fee.
        shares += credit / price
        assert cash > -1e-8 and (shares >= -1e-12).all()
        positions = shares * price
        value = cash + positions.sum()
        if not np.isclose(value, before - (sold + bought) * cost, atol=1e-7, rtol=1e-13):
            raise ArithmeticError("Cash/share ledger failed to balance")
        pending = np.zeros(3)
        if scheduled and last_price is not None and cash > 1e-8:
            deficit = np.maximum(0., target * value - positions)
            if deficit.sum() > 0:
                # Dollar amounts locked here, before the next close is known.
                pending = (cash / (1 + cost)) * deficit / deficit.sum()
        records.append((date, value / last_value - 1, (sold + bought) / before,
                        positions[0] / value, cash / value, sold, bought, value))
        last_price, last_value = price, value
    assert pending.sum() == 0
    return pd.DataFrame(records, columns=["Date","ret","turn","w","cash_w",
                                          "sold_usd","bought_usd","equity"]).set_index("Date")


if __name__ == "__main__":
    all_p = pd.read_csv("data/prices.csv", parse_dates=["Date"], index_col="Date")
    p = all_p.loc["2018":"2025"]
    q, d = quotes_and_distributions(p.index)
    lock = json.loads((OUT / "selection.json").read_text())
    fixed = {"MATCH": lock["match_weight"]}
    rows = []
    paths = []
    for name in [lock["winner"], "MATCH", "QQQ"]:
        target = orders(p, signals(all_p.QQQ), name, fixed, 0)
        path = staged(q, d, target, .0005)
        paths.append(path.assign(name=name))
        rows.append(dict(name=name, **stats(path),
                         stranded_cash_max=path.cash_w.max(),
                         stranded_cash_mean=path.cash_w.mean(),
                         net_sells_days=(path.sold_usd>1e-8).sum()))
    pd.concat(paths).to_csv(OUT / "execution_sharedollar_paths.csv")
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "execution_sharedollar.csv", index=False)
    print(summary.to_string(index=False))
