"""Fetch public literature into a local immutable-addressed request ledger; no accounts."""
import argparse
import csv
import datetime as dt
import hashlib
from pathlib import Path
import subprocess
import urllib.parse

ROOT = Path(__file__).resolve().parent
CATALOG = {
    "moreira": "https://www.nber.org/papers/w22208",
    "cederburg": "https://doi.org/10.1016/j.jfineco.2020.04.015",
    "voltarget-sp": "https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-risk-control.pdf",
    "vix-method": "https://cdn.cboe.com/api/global/us_indices/governance/VIX_Methodology.pdf",
    "vxn": "https://www.cboe.com/us/indices/dashboard/vxn/",
    "trend": "https://www.aqr.com/Insights/Research/Journal-Article/Time-Series-Momentum",
    "trend-data": "https://www.aqr.com/Insights/Datasets/Time-Series-Momentum-Original-Paper-Data",
    "variance-premium": "https://doi.org/10.1093/rfs/hhp008",
    "trend-crash": "https://www.nber.org/papers/w20439",
    "multiple": "https://www.nber.org/papers/w20592",
    "letf": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1404708",
    "volcrit-ref": "cross:On the performance of volatility-managed portfolios Cederburg",
    "trendcrit-ref": "cross:Time series momentum and volatility scaling Kim Tse Wald",
    "diversification-ref": "cross:Diversification Return Portfolio Rebalancing Willenbrock",
    "cppi-ref": "cross:Theory of constant proportion portfolio insurance Black Perold",
    "volcond-ref": "cross:Conditional Volatility Targeting Bongaerts Kang Van Dijk",
    "implied-ref": "cross:Implied Volatility Spreads and Expected Market Returns implied-realized volatility forecast Christensen Prabhala",
}
def fetch(key,url):
    dest=ROOT/(key+(".json" if url.startswith("cross:") else ".raw"))
    if url.startswith("cross:"):
        url="https://api.crossref.org/works?"+urllib.parse.urlencode({"query.bibliographic":url[6:],"rows":2,"select":"title,author,DOI,abstract,published"})
    cmd=["curl","-LsS","--max-time","20","-o",str(dest),"-w","%{http_code}\t%{url_effective}",url]
    res=subprocess.run(cmd,capture_output=True,text=True)
    http,_,final=res.stdout.partition("\t")
    payload=dest.read_bytes() if dest.is_file() else b""
    print(key,http,len(payload),flush=True)
    return [key,dt.datetime.now(dt.timezone.utc).isoformat(),url,final,res.returncode,http,len(payload),hashlib.sha256(payload).hexdigest(),res.stderr.strip()]

if __name__=="__main__":
    import concurrent.futures
    parser=argparse.ArgumentParser()
    parser.add_argument("keys",nargs="*"); parser.add_argument("--url")
    args=parser.parse_args()
    jobs=[(k,args.url or CATALOG[k]) for k in args.keys]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda x:fetch(*x),jobs))
    ledger=ROOT/"downloads.tsv"
    first=not ledger.exists()
    with ledger.open("a") as f:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        if first: writer.writerow("id utc url effective_url curl_exit http bytes sha256 error".split())
        writer.writerows(rows)
