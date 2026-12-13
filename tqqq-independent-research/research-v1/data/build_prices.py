"""Build return-level series offline from frozen Yahoo public charts."""
from pathlib import Path
import json
import pandas as pd

HERE = Path(__file__).resolve().parent
TICKERS = ("TQQQ", "QQQ", "BIL")


def market_dates(epochs):
    return (pd.to_datetime(epochs, unit="s", utc=True).tz_convert("America/New_York")
            .normalize().tz_localize(None).rename("Date"))


def chart(ticker):
    chart = json.loads((HERE / "raw" / f"query2_{ticker}.json").read_text())["chart"]
    assert chart["error"] is None
    r = chart["result"][0]
    assert r["meta"]["symbol"] == ticker and r["meta"]["currency"] == "USD"
    dates = market_dates(r["timestamp"])
    assert dates.is_unique and dates.is_monotonic_increasing
    df = pd.DataFrame(r["indicators"]["quote"][0], index=dates)
    df["adjclose"] = r["indicators"]["adjclose"][0]["adjclose"]
    assert df.notna().all().all() and (df[["close","open","low","high","adjclose"]] > 0).all().all()
    return df, r.get("events", {})


if __name__ == "__main__":
    data = {ticker: chart(ticker)[0]["adjclose"] for ticker in TICKERS}
    assert data["QQQ"].index.equals(data["BIL"].index)
    assert data["TQQQ"].index.equals(data["QQQ"].loc[data["TQQQ"].index[0]:].index)
    assert all(s.index[-1] == pd.Timestamp("2025-12-31") for s in data.values())
    pd.DataFrame(data).to_csv(HERE / "prices.csv")
