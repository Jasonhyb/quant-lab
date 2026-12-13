"""List every acquisition attempt and build an auditable local receipt.

--download DIR fetches a new HTTP snapshot into a NEW directory.
Never refresh frozen raw inputs in place. Massive was obtained through its MCP;
its rows are bundled and require no connection for replication.
"""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
YAHOO = "https://query2.finance.yahoo.com/v8/finance/chart/"
QUERY = "?period1=1230768000&period2=1767225600&interval=1d&events=div%2Csplits"
SEC = "https://www.sec.gov/Archives/edgar/data/1067839/"
MASSIVE = "https://api.massive.com/stocks/v1/dividends?"
ENTRIES = [
    ("",YAHOO.replace("query2","query1")+"TQQQ"+QUERY,"sandbox-000","sandbox proxy unreachable; subsequent requests required escalated public network"),
    ("query1_tqqq_probe.txt",YAHOO.replace("query2","query1")+"TQQQ"+QUERY,"429","rate-limited"),
    *[(f"query2_{s}.json",YAHOO+s+QUERY,"200","base chart; valid JSON") for s in ["TQQQ","QQQ","BIL"]],
    ("","https://api.massive.com/v2/aggs/ticker/TQQQ/range/1/day/2010-02-11/2010-02-19?adjusted=true&sort=asc","not-entitled","Massive MCP archival aggregate bars unavailable on plan"),
    ("proshares_nav.txt","https://accounts.profunds.com/etfdata/ByFund/TQQQ-historical_nav.csv","200","official NAV daily cross-check; filter dates"),
    ("totalrealreturns.txt","https://totalrealreturns.com/n/TQQQ,QQQ,BIL?start=2010-02-11&end=2025-12-31","200","nominal annual published total returns; table filtered to 2011-2025"),
    ("stooq_tqqq.txt","https://stooq.com/q/d/l/?s=tqqq.us&i=d&d1=20241220&d2=20250107","200","JavaScript verification page; no data"),
    ("stockanalysis_bil.txt","https://stockanalysis.com/etf/bil/dividend/","200","auxiliary page; unused"),
    ("qqq_all_actions.json",YAHOO+"QQQ"+QUERY+"%2CcapitalGains","200","only dividends in returned events; September 2020 absent"),
    ("nasdaq_qqq.txt","https://api.nasdaq.com/api/quote/QQQ/dividends?assetclass=etf&fromdate=2009-01-01&todate=2025-12-31&limit=600","200","exchange dividend history; used 2013-25 only"),
    ("stockanalysis_qqq.txt","https://stockanalysis.com/etf/qqq/dividend/","200","insufficient older-history coverage; unused"),
    ("invesco_qqq_ajax.txt","https://www.invesco.com/us/financial-products/etfs/holdings/holdingsDownload?productId=QQQ&ticker=QQQ","200","HTML; no historical action table located"),
    ("dividendmax_qqq.txt","https://www.dividendmax.com/united-states/nasdaq/exchange-traded-funds/invesco-qqq-trust-series-1/dividends","404","not found"),
    ("stockanalysis_qqqmax.txt","https://stockanalysis.com/etf/qqq/dividend/?p=custom&start=2009-01-01&end=2013-12-31","200","insufficient older-history coverage; unused"),
    ("dividendchannel_qqq.txt","https://www.dividendchannel.com/symbol/qqq/","200","no 2011 text"),
    ("financecharts_qqq.txt","https://www.financecharts.com/etfs/QQQ/dividends","403","access denied; no data used"),
    ("invesco_qqq_page.txt","https://www.invesco.com/us/financial-products/etfs/product-detail?audienceType=Investor&ticker=QQQ","200","no dated early ex-dividend ledger"),
    ("massive_qqq_2009_2012.csv",MASSIVE+"ticker=QQQ&ex_dividend_date.gte=2009-01-01&ex_dividend_date.lte=2012-12-31&limit=100","MCP-ok","MCP response CSV; archived QQQ records"),
    ("sec_qqq_filings.json","https://data.sec.gov/submissions/CIK0001067839.json","200","locate original fund financial statements"),
    ("annual2012.txt",SEC+"000110465913005075/a12-24340_1n30b2.htm","200","Financial Highlights fiscal year ended September 30 2012"),
    ("annual2011.txt",SEC+"000110465912003105/a11-28102_1n30b2.htm","200","Financial Highlights fiscal year ended September 30 2011"),
    ("annual2010.txt",SEC+"000110465910064790/a10-18275_1n30b2.htm","200","Financial Highlights fiscal year ended September 30 2010"),
    ("massive_qqqq_2009_2011.csv",MASSIVE+"ticker=QQQQ&ex_dividend_date.gte=2009-01-01&ex_dividend_date.lte=2011-03-31&limit=100","MCP-ok","MCP response CSV; legacy QQQQ ticker"),
]


def manifest():
    with (HERE/"access.csv").open("w",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["file","url","retrieval_status","result","saved_utc","bytes","sha256"])
        for name,url,status,note in ENTRIES:
            p = HERE/"raw"/name
            fields = ["","",""]
            if name:
                fields = [datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat(),
                          p.stat().st_size, sha256(p.read_bytes()).hexdigest()]
            writer.writerow([name,url,status,note,*fields])


def refresh(dest):
    dest.mkdir(parents=True,exist_ok=False)
    for name,url,status,note in ENTRIES:
        if not name or not status=="200" or "no data" in note:
            continue
        subprocess.run(["curl","-fLsS","--max-time","30","-A","Mozilla/5.0","-o",str(dest/name),url],check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', type=Path)
    args = parser.parse_args()
    if args.download:
        refresh(args.download)
    else:
        manifest()
