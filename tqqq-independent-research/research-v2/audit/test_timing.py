"""Known-answer tests for calendar boundaries, archive labels and signal visibility."""
from check_history import desired, frequency_days
import numpy as np
import pandas as pd


def main():
    dates = pd.bdate_range("2018-01-01", periods=100)
    assets = "TQQQ QQQ BIL QLD GLD IEF HYG LQD RSP SPY".split()
    quotes = pd.DataFrame(100., index=dates, columns=assets)
    x = np.arange(len(dates))
    quotes.QQQ = 100 * np.exp(.003*x + .03*np.sin(x/2))
    opts = pd.DataFrame({"VIX": 11., "VIX3M": 12.}, index=dates)
    date = dates[80]
    initial = desired("V21W", date, quotes, opts)
    opts.loc[dates[79]:, "VIX"] = 60.
    assert desired("IcurveW", date, quotes, opts).equals(initial)
    opts.loc[dates[78], "VIX"] = 60.
    assert np.isclose(desired("IcurveW", date, quotes, opts).TQQQ, .35*initial.TQQQ)
    opts.loc[dates[75]:dates[78], "VIX"] = np.nan
    assert desired("IcurveW", date, quotes, opts).equals(initial)
    quotes.loc[date:, "QQQ"] = 200.
    assert desired("V21W", date, quotes, opts).equals(initial)
    credit_off = desired("XcreditW", date, quotes, opts).TQQQ
    quotes.loc[dates[79], "HYG"] = 101.
    credit_on = desired("XcreditW", date, quotes, opts).TQQQ
    assert np.isclose(credit_off, .35*credit_on)
    mix = desired("LmixW", date, quotes, opts)
    assert np.isclose(mix.sum(), 1) and np.isclose(mix.TQQQ * 3 + mix.QLD * 2 + mix.QQQ, 3 * initial.TQQQ)
    crossed = pd.DatetimeIndex(["2018-12-28","2018-12-31","2019-01-02","2019-01-07"])
    assert frequency_days(crossed, "V21W") == list(crossed[[0,1,3]])
    print("Signal lookback, option lag and fallback, ladder, ISO-week fixtures passed.")


if __name__ == "__main__":
    main()
