"""Fetch the study's public market data into a new directory; never replace frozen files."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse,json,subprocess

TICKERS = "TQQQ QQQ BIL QLD GLD IEF HYG LQD RSP SPY".split()
CHART = "https://query2.finance.yahoo.com/v8/finance/chart/{}?period1=1230768000&period2=1796083200&interval=1d&events=div%2Csplits%2CcapitalGains"
TRR = "https://totalrealreturns.com/n/{}?start=2010-02-11&end=2025-12-31"
NAV = "https://accounts.profunds.com/etfdata/ByFund/{}-historical_nav.csv"


def download(item):
    url,path = item
    if path.exists():
        return path.name, "exists"
    result = subprocess.run(["curl","-fLsS","--max-time","35","-A","Mozilla/5.0","-w","%{http_code} %{size_download}","-o",str(path),url],capture_output=True,text=True)
    return path.name,result.returncode,result.stdout,result.stderr


def jobs(dest):
    return [(CHART.format(s),dest/(s+".json")) for s in TICKERS]+[
        (TRR.format(s),dest/("annual_"+s+".html")) for s in TICKERS]+[
        (NAV.format(s),dest/(s+"_nav.csv")) for s in ["TQQQ","QLD"]]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    opts=parser.parse_args()
    opts.destination.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for info in pool.map(download,jobs(opts.destination)):
            print(*info)
