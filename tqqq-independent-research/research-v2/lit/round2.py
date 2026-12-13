import collect as c
import csv
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
queries={
"vol-managed":"Volatility-Managed Portfolios Moreira Muir",
"vol-crit":"On the performance of volatility-managed portfolios",
"var-prem":"Expected stock returns and variance risk premia",
"trend-crit":"Time series momentum and volatility scaling",
"div-return":"Diversification Return, Portfolio Rebalancing, and the Commodity Return Puzzle",
"multiple-test":"and the Cross-Section of Expected Returns Harvey Liu Zhu",
"cppi":"Theory of constant proportion portfolio insurance",
"constarget":"Conditional volatility targeting Bongaerts",
}
doi={"vol-managed":"10.1111/jofi.12513","vol-crit":"10.1016/j.jfineco.2020.04.015","var-prem":"10.1093/rfs/hhp008","trend-crit":"10.1016/j.finmar.2016.05.003","multiple-test":"10.1093/rfs/hhv059","cppi":"10.1016/0165-1889(92)90043-e","div-return":"10.2469/faj.v67.n4.1"}
jobs={k:("https://api.openalex.org/works/https://doi.org/"+doi[k] if k in doi else "https://api.openalex.org/works?"+urlencode({"search":v,"per_page":2})) for k,v in queries.items()}
jobs.update({
"moreira-ssrn":"https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2659431",
"multiple-ssrn":"https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2249314",
"bol-duke":"https://public.econ.duke.edu/~boller/Published_Papers/rfs_09.pdf",
"riskcontrol":"https://www.spglobal.com/spdji/en/indices/multi-asset/sp-500-daily-risk-control-10-index/",
"cppi-cont":"https://papers.ssrn.com/sol3/papers.cfm?abstract_id=939315",
"volcrit-ideas":"https://ideas.repec.org/a/eee/jfinec/v138y2020i1p95-117.html",
"trendcrit-ideas":"https://ideas.repec.org/a/eee/finmar/v30y2016icp103-124.html",
})
with ThreadPoolExecutor(max_workers=3) as pool, (c.ROOT/"downloads.tsv").open("a") as fd:
 csv.writer(fd,delimiter="\t",lineterminator="\n").writerows(pool.map(lambda t:c.fetch(*t),jobs.items()))
