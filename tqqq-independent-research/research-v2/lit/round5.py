import collect as c
import csv
from concurrent.futures import ThreadPoolExecutor
jobs={
"credit":"https://api.openalex.org/works/https://doi.org/10.1257/aer.102.4.1692",
"reversal":"https://api.openalex.org/works/https://doi.org/10.1093/rfs/hhs066",
"term":"https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2548050",
"gold":"https://api.openalex.org/works/https://doi.org/10.1111/j.1540-6288.2010.00244.x",
}
with ThreadPoolExecutor(max_workers=2) as pool,(c.ROOT/"downloads.tsv").open("a") as fd:
 csv.writer(fd,delimiter="\t",lineterminator="\n").writerows(pool.map(lambda t:c.fetch(*t),jobs.items()))
