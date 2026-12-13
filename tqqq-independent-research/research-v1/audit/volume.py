"""Post-selection implementation check on the $100k holdout account."""
import json
import math
from functools import reduce
from pathlib import Path

import numpy as np
import pandas as pd
from signals import independent_targets
from reconcile import ASSETS, post_trade_value, read_frame


def tape(asset):
    path = Path(f"data/raw/query2_{asset}.json")
    record = json.loads(path.read_text())["chart"]["result"][0]
    dates = pd.to_datetime(record["timestamp"], unit="s", utc=True).tz_convert("America/New_York")
    quotes = pd.DataFrame(record["indicators"]["quote"][0], index=dates.tz_localize(None).normalize())
    splits = record.get("events", {}).get("splits", {})
    factors = pd.Series(1., index=quotes.index)
    for event in splits.values():
        date = pd.Timestamp(event["date"], unit="s", tz="UTC").tz_convert("America/New_York").date()
        factors.loc[factors.index < pd.Timestamp(date)] *= event["numerator"] / event["denominator"]
    gcds = []
    for ratio in factors.unique():
        vols = quotes.loc[factors.eq(ratio), "volume"].astype(int)
        gcds.append(dict(asset=asset, first=vols.index[0].date().isoformat(),
                         last=vols.index[-1].date().isoformat(), sessions=len(vols),
                         subsequent_split_factor=ratio, volume_gcd=reduce(math.gcd, vols),
                         expected_round_lot_step=100 * ratio))
    return quotes.close * quotes.volume, gcds


def main():
    prices = read_frame("data/prices.csv")
    selection = json.loads(Path("results/selection.json").read_text())
    p = prices.loc["2018":"2025", ASSETS]
    targets = independent_targets(selection["winner"], prices, p.index)
    tapes, gcds = {}, []
    for asset in ("TQQQ", "BIL"):
        tapes[asset], checks = tape(asset)
        gcds.extend(checks)
    pd.DataFrame(gcds).to_csv("audit/volume_split_checks.csv", index=False)
    units = np.zeros(3)
    cash = 100000.
    rows = []
    for date in p.index:
        goals = targets.loc[date].to_numpy()
        if np.isnan(goals).all():
            continue
        quote = p.loc[date].to_numpy()
        old = units * quote
        before = cash + old.sum()
        after = post_trade_value(before, old, goals, .0005)
        trade = goals * after - old
        for asset in tapes:
            order = trade[ASSETS.index(asset)]
            turnover_proxy = tapes[asset].loc[date]
            assert turnover_proxy > 0
            rows.append(dict(date=str(date.date()), asset=asset, pretrade_nav=before,
                             signed_order_usd=order, absolute_order_usd=abs(order),
                             close_times_volume_usd=turnover_proxy,
                             fraction_daily_dollar_volume=abs(order) / turnover_proxy))
        units = after * goals / quote
        cash = 0.
    rows = pd.DataFrame(rows)
    rows.to_csv("audit/volume_orders.csv", index=False)
    results = {}
    for asset, group in rows.groupby("asset"):
        results[asset] = {
            "max_order": group.loc[group.absolute_order_usd.idxmax()].to_dict(),
            "max_fraction": group.loc[group.fraction_daily_dollar_volume.idxmax()].to_dict()}
    Path("audit/volume_summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
