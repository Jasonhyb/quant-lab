"""Verify the production account recursion against independent marked holdings."""
import numpy as np
import pandas as pd
from run import account,data

def check():
    q,t,rate,days=data()
    assert q.index.is_monotonic_increasing and t.index.is_monotonic_increasing
    assert q.index.max()==t.index.max()==pd.Timestamp("2025-12-31")
    assert (q>0).all() and (t>0).all() and len(q)==6746 and len(t)==3997
    sig=(.40/(3*q.pct_change().rolling(21).std()*np.sqrt(252))).clip(upper=1).shift()
    risky=3*q.pct_change()-2*(rate+.005)*days/360-.0095*days/365
    cash=rate*days/360-.0014*days/365
    risky=risky.loc['2000':'2025'];cash=cash.reindex(risky.index);sig=sig.reindex(risky.index)
    fees=.0005
    peaks=[]
    for freq,period in [('M','M'),('W','W-FRI')]:
        expected=account(risky,cash,sig,freq)[0].add(1).cumprod().values
        a=b=0.;actual=[]
        dates=risky.index.to_period(period)
        for i,(u,v,w) in enumerate(zip(risky,cash,sig)):
            a*=1+u
            b*=1+v
            if i==0:
                x=1/(1+fees)
                a,b=x*w,x*(1-w)
            elif dates[i]!=dates[i-1]:
                pre=a+b
                lo=0.; hi=pre
                for _ in range(52):
                    x=(lo+hi)/2
                    bill=x+fees*(abs(x*w-a)+abs(x*(1-w)-b))
                    if bill>pre:hi=x
                    else:lo=x
                a,b=x*w,x*(1-w)
            actual.append(a+b)
        err=np.max(np.abs(np.array(actual)/expected-1))
        assert err<1e-11
        peaks.append((freq,err))
    print("Independent marked-position NAV error",peaks)

if __name__=='__main__':check()
