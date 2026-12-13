"""Reconcile QQQ dividends via two tickers of Massive and the Nasdaq ledger."""
from build_prices import HERE, chart
import json
import pandas as pd

nasdaq = pd.DataFrame(json.loads((HERE/"raw/nasdaq_qqq.txt").read_text())["data"]["dividends"]["rows"])
nasdaq.index = pd.to_datetime(nasdaq.exOrEffDate)
nasdaq = nasdaq.loc["2013-01-01" <= nasdaq.index]
nasdaq = nasdaq.loc[nasdaq.index <= "2025-12-31", "amount"].str.strip("$").astype(float)
legacy = pd.concat([pd.read_csv(file) for file in sorted((HERE/"raw").glob("massive_qqq*.csv"))])
legacy.index = pd.to_datetime(legacy.ex_dividend_date)
div = pd.concat([legacy.split_adjusted_cash_amount, nasdaq]).sort_index()
assert div.index.is_unique and div.index.min().year == 2009
raw, _ = chart("QQQ")
assert div.index.isin(raw.index).all()
cash = div.reindex(raw.index, fill_value=0)
new_ret = (raw.close + cash) / raw.close.shift()
adjusted = new_ret.fillna(1.).cumprod() * raw.adjclose.iloc[0]
base = pd.read_csv(HERE / "prices.csv", index_col="Date", parse_dates=True)
base["QQQ"] = adjusted
base.to_csv(HERE / "prices_sensitivity.csv")
div.rename("cash_per_share").to_csv(HERE/"qqq_reconciled_events.csv",index_label="ex_date")
