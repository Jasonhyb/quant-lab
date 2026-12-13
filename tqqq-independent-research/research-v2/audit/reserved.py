"""Post-lock replay and additive attribution using the preserved 2026 evaluation window."""
import math

import numpy as np
import pandas as pd

from check_history import ROOT, desired, frequency_days, read_dated
from ledger import replay


def monthly_goal(name, day, prices):
    if name not in {"BgoldM","BtrendGoldM","BgoldFixM"}:
        return desired(name, day, prices, None)
    w = .7 if name == "BgoldFixM" else desired(
        "TmaM" if name == "BtrendGoldM" else "V21M", day, prices, None)["TQQQ"]
    g = (1-w) * (.5 if name == "BtrendGoldM" else 1.)
    alloc = pd.Series(0., index=prices.columns)
    alloc["TQQQ"], alloc["GLD"], alloc["BIL"] = w, g, 1-w-g
    return alloc


def main():
    outputs = ROOT / "out/reserved"
    data = pd.concat([read_dated(ROOT / "data/prices_through_2025.csv"),
                      read_dated(ROOT / "data/prices_2026_reserved.csv")])
    with np.load(outputs / "base.npz", allow_pickle=False) as z:
        names = z["names"].astype(str).tolist()
        assets = z["assets"].astype(str).tolist()
        dates = pd.DatetimeIndex(pd.to_datetime(z["dates"].astype(str)))
        orders, stated_ret, stated_turn = z["orders"], z["ret"], z["turn"]
    assert dates.equals(data.loc["2026"].index) and dates.max() == pd.Timestamp("2026-11-30")
    prices = data.loc[dates, assets]
    choices = pd.read_csv(outputs/"choices.csv").set_index("selector").chosen
    hist = ROOT / "out/history"
    train = read_dated(hist / "training.csv.gz")
    turnover = read_dated(hist / "trades.csv.gz")
    assert train.index[0].year == 2011 and train.index[-1].year == 2025
    assert train.index.equals(turnover.index)
    families = pd.read_csv(hist/"catalog.csv").set_index("name").family
    yrs = (train.index[-1]-train.index[0]).days/365.2425
    independently_selected = []
    for sel in ("dyn40","sta40","vol40"):
        universe = sorted(k for k in train if (families[k] not in {"B","S"} if sel == "dyn40"
                           else families[k] == ("S" if sel == "sta40" else "V")))
        eligible = [k for k in universe if train[k].std()*math.sqrt(252) <= .40
                    and turnover[k].sum()/yrs <= 6]
        selected = max(eligible, key=lambda k: math.fsum(map(math.log1p, train[k]))/len(train))
        assert selected == choices[sel]
        independently_selected.append(dict(selector=sel, rule=selected, eligible=len(eligible)))
    pd.DataFrame(independently_selected).to_csv(ROOT/"audit/reserved_selection.csv",index=False)

    routes = {n:n for n in ["BgoldM","BtrendGoldM","V21M","BgoldFixM"]}
    routes.update({s:choices[s] for s in ("dyn40","sta40","vol40")})
    ranked = []
    moves = prices.pct_change(fill_method=None).fillna(0.)
    pnl = {}
    for code, rule in routes.items():
        assert rule in {"BgoldM","BtrendGoldM","V21M","BgoldFixM","TmaM","BAL_65","V21M_x70"}
        frame = pd.DataFrame(np.nan, index=dates, columns=assets)
        for day in frequency_days(dates, "M"):
            frame.loc[day] = monthly_goal(rule, day, data[assets])
        ix = names.index(code)
        recorded = orders[:,ix]
        np.testing.assert_allclose(frame,recorded,rtol=0,atol=1e-9,equal_nan=True)
        # Use only independently reconstructed targets for these account paths.
        path, w = replay(prices, frame, 5., initial_wealth=1.)
        prev_value = w.mul(path.nav, axis=0).shift(1).fillna(0.)
        contributions = prev_value * moves
        contributions["fees"] = -path.fee
        assert np.max(abs(contributions.sum(axis=1) - path.nav.diff().fillna(path.nav.iloc[0]-1))) < 1e-12
        pnl[code] = contributions
        nav=np.r_[1,path.nav]
        err = dict(orders_max_abs=float(np.nanmax(np.abs(recorded-frame))),
                   return_max_abs=float(abs(path.ret - stated_ret[:,ix]).max()),
                   turnover_max_abs=float(abs(path.turn - stated_turn[:,ix]).max()),
                   net_value_max_relative=float(abs(path.nav / np.cumprod(1+stated_ret[:,ix])-1).max()))
        assert max(err.values()) < 1e-9
        ranked.append(dict(name=code, rule=rule, **err, end_r=nav[-1]-1,
                           max_dd=1-(nav/np.maximum.accumulate(nav)).min(),
                           sessions=len(dates), signal_count=int(frame.notna().all(axis=1).sum())))
    out = pd.DataFrame(ranked)
    out.to_csv(ROOT/"audit/reserved_paths.csv", index=False)
    # P&L in units of initial wealth. The monthly rows can be added exactly to
    # the full cumulative return difference; not the difference of monthly returns.
    comp = (pnl["BgoldM"] - pnl["V21M"])[["TQQQ","GLD","BIL","fees"]]
    mo = comp.groupby(comp.index.to_period("M")).sum()
    mo["total"] = mo.sum(axis=1)
    mo["gold_portfolio_pnl"] = pnl["BgoldM"].sum(axis=1).groupby(comp.index.to_period("M")).sum()
    mo["bill_portfolio_pnl"] = pnl["V21M"].sum(axis=1).groupby(comp.index.to_period("M")).sum()
    total = mo.sum()
    assert abs(total["total"] - (out.iloc[0]["end_r"] - out.iloc[2]["end_r"])) < 1e-10
    mo.to_csv(ROOT/"audit/reserved_monthly_attribution.csv", index_label="month")
    print(out.round(6).to_string(index=False))
    print(mo.round(5).to_string())
    print("Aggregate", total.to_json())


if __name__ == "__main__":
    main()
