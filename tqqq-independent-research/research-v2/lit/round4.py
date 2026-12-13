import collect as c
import csv
from concurrent.futures import ThreadPoolExecutor
jobs={
"cppi-gap-author":"https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1021084",
"cond-pub":"https://ideas.repec.org/a/taf/ufajxx/v76y2020i4p54-71.html",
"cond-search":"cross:Conditional volatility targeting Bongaerts Kang van Dijk",
"perfan":"https://rdrr.io/cran/PerformanceAnalytics/src/R/Return.portfolio.R",
"index-pars":"https://www.spglobal.com/spdji/en/documents/additional-material/sp-risk-control-indices-parameters.pdf"
}
with ThreadPoolExecutor(max_workers=2) as pool,(c.ROOT/"downloads.tsv").open("a") as fd:
 csv.writer(fd,delimiter="\t",lineterminator="\n").writerows(pool.map(lambda t:c.fetch(*t),jobs.items()))
