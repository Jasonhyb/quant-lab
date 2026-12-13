import collect as c
import csv
from concurrent.futures import ThreadPoolExecutor
jobs={
"vxn-method":"https://cdn.cboe.com/resources/indices/governance/Volatility_Index_Methodology_Selected_Broad_Based_Index_Equity_and_ETF_Volatility_Indices.pdf",
"trend-workbook":"https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Time-Series-Momentum-Original-Paper-Data.xlsx",
"div-paper":"https://arxiv.org/pdf/1109.1256",
"cppi-gap":"https://www.cmap.polytechnique.fr/~rama/papers/CPPI.pdf",
"cppi-gap-search":"cross:Constant proportion portfolio insurance in presence of jumps in asset prices Cont Tankov",
"riskcontrol-pdf":"https://www.spglobal.com/spdji/en/documents/methodologies/methodology-index-math.pdf",
"cond-vol":"https://repub.eur.nl/pub/129561",
"selection":"https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551",
}
with ThreadPoolExecutor(max_workers=2) as pool,(c.ROOT/"downloads.tsv").open("a") as fd:
 csv.writer(fd,delimiter="\t",lineterminator="\n").writerows(pool.map(lambda t:c.fetch(*t),jobs.items()))
