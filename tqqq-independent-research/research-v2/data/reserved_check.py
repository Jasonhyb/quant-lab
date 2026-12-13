"""Read frozen reserved-period cross-references. No strategy selection or fitting."""
import base64
import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
from lxml import html
from build_prices import chart

HERE=Path(__file__).resolve().parent
ASSETS=["TQQQ","QQQ","GLD","QLD","BIL"]
STARTS=["2025-12-31","2026-01-02"]
END="2026-11-30"


def trr():
    doc=html.parse(HERE/"reserved_check_five.html")
    scripts=doc.xpath('//script/text()')
    date_source=next(s for s in scripts if 'let sharedDatesColumnInput = [' in s)
    packed_dates=json.loads(re.search(r'let sharedDatesColumnInput = (\[.*?\]);',date_source)[1])
    dates=pd.to_datetime(np.cumsum(packed_dates),unit='D')
    script=doc.xpath('//div[@id="price-chart-plot-holder"]/following-sibling::script[1]/text()')[0]
    packed=re.findall(r'window.decodeFloat32Column\("([^"]+)"\)',script.split("];",1)[0])
    assert len(packed)==len(ASSETS)
    frame=pd.DataFrame({s:np.frombuffer(base64.b64decode(v),dtype='<f4').astype(float)
                        for s,v in zip(ASSETS,packed)},index=dates)
    # Confirm labels, order and end levels against the site's rendered HTML dollar totals.
    rows=doc.xpath('//h3[normalize-space(.)="Growth of $10,000 Summary"]/following-sibling::table[1]//tr')[1:]
    assert len(rows)==len(ASSETS)
    for sym,row in zip(ASSETS,rows):
        text=" ".join(row.text_content().split())
        assert text.startswith(sym+" ")
        dollars=re.findall(r"\$([0-9,.]+)",text)
        rounded=float(dollars[-1].replace(",",""))
        assert abs(frame.loc[END,sym]-rounded)<0.006
    return frame


def get_nav(symbol):
    nav=pd.read_csv(HERE/"raw"/(symbol+"_nav.csv"),parse_dates=["Date"],date_format="%m/%d/%Y").set_index("Date").sort_index().NAV
    events=json.loads((HERE/("reserved_check_dist_"+symbol+".json")).read_text())
    amounts=pd.Series({pd.to_datetime(r["ExDate"]):float(r["Dividend"]) for r in events})
    # Issuer data are split-normalized. Crediting total distributions at ex-date close.
    ret=(nav+amounts.reindex(nav.index,fill_value=0))/nav.shift()
    return nav,ret


def main():
    reference=trr()
    output=[]
    for sym in ASSETS:
        d,_=chart(sym)
        assert reference.index.equals(d.loc[STARTS[0]:END].index)
        nav,rnav=get_nav(sym) if sym in ["QLD","TQQQ"] else (None,None)
        for s in STARTS:
            index=d.loc[s:END].index
            vendor=d.loc[END,"adjclose"]/d.loc[s,"adjclose"]-1
            published=reference.loc[END,sym]/reference.loc[s,sym]-1
            daydiff=(d.loc[index,"adjclose"].pct_change()-reference.loc[index,sym].pct_change()).abs()*1e4
            issuer=(rnav.loc[index[1:]].prod()-1) if nav is not None else np.nan
            output.append(dict(symbol=sym,start=s,end=END,start_market_close=d.loc[s,"close"],
                               end_market_close=d.loc[END,"close"],yahoo=vendor,public_reference=published,
                               yahoo_minus_reference_bp=(vendor-published)*1e4,maximum_daily_gap_bp=daydiff.max(),
                               issuer_nav_total_return=issuer,yahoo_minus_nav_bp=(vendor-issuer)*1e4,
                               one_time_entry_5bp= (1+vendor)/1.0005-1))
    df=pd.DataFrame(output)
    df.to_csv(HERE/"reserved_check_results.csv",index=False)
    print(df[df.start==STARTS[1]].to_string(index=False))


if __name__=="__main__":
    main()
