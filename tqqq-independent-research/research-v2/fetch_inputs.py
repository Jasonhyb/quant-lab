"""Prepare the public v2 research checkout. Run --list to preview URLs without network."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "data"))
from fetch_charts import CHART, TICKERS

SYMBOLS = ("VXN", "VIX", "VIX3M")
CBOE = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{}_History.csv"


def sources(audits):
    result = {f"data/raw/{s}.json": CHART.format(s) for s in TICKERS}
    for s in SYMBOLS:
        result[f"options/raw/{s}_History.csv"] = CBOE.format(s)
    if audits:
        with (ROOT/"data/sources.csv").open() as fp:
            for row in csv.DictReader(fp):
                if row["name"] and row["status"] == "200":
                    result[f"data/raw/{row['name']}"] = row["url"]
        for s in SYMBOLS:
            result[f"options/raw/yahoo_{s}.json"] = (
                f"https://query1.finance.yahoo.com/v8/finance/chart/%5E{s}"
                "?period1=1230768000&period2=1796083200&interval=1d")
        result["data/reserved_check_five.html"] = (
            "https://totalrealreturns.com/n/TQQQ,QQQ,GLD,QLD,BIL?start=2025-12-31&end=2026-11-30")
        for s in ("TQQQ", "QLD"):
            result[f"data/reserved_check_dist_{s}.json"] = (
                f"https://www.proshares.com/api/distributionsummary/?fund={s}&year=2026")
    return result


def read_options(directory):
    import pandas as pd
    closes = {}
    for symbol in SYMBOLS:
        bars = pd.read_csv(directory / f"{symbol}_History.csv")
        index = pd.to_datetime(bars["DATE"], format="%m/%d/%Y")
        series = bars.set_index(index).CLOSE
        if not series.index.is_unique or not series.index.is_monotonic_increasing:
            raise ValueError(f"Unexpected date ordering in {symbol}")
        sample = series.loc["2009-01-01":"2026-11-30"]
        if sample.empty or sample.isna().any() or (sample <= 0).any():
            raise ValueError(f"Invalid Cboe closes for {symbol}")
        closes[symbol] = sample
    return pd.DataFrame(closes).sort_index().rename_axis("Date")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-inputs", action="store_true", help="also retrieve available secondary sources")
    parser.add_argument("--list", action="store_true", help="print only the required filenames and source URLs")
    parser.add_argument("--prepare-only", action="store_true", help="construct market panels using existing core sources")
    args = parser.parse_args()
    jobs = sources(args.audit_inputs)
    if args.list:
        for name, url in jobs.items():
            print(f"{name}\t{url}")
        return
    if not args.prepare_only:
        for name, url in jobs.items():
            dest = ROOT / name
            if dest.is_file() and dest.stat().st_size > 0:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as handle:
                tmp = Path(handle.name)
            try:
                subprocess.run(["curl", "-fLsS", "--max-time", "45", "--retry", "1", "-A", "Mozilla/5.0",
                                "-o", str(tmp), url], check=True)
                if not tmp.stat().st_size:
                    raise ValueError(f"Empty response for {url}")
                tmp.replace(dest)
            finally:
                tmp.unlink(missing_ok=True)
    subprocess.run([sys.executable, str(ROOT/"data/build_prices.py")], cwd=ROOT, check=True)
    output = read_options(ROOT/"options/raw")
    output.to_csv(ROOT/"options/options.csv", float_format="%.6f")


if __name__ == "__main__":
    main()
