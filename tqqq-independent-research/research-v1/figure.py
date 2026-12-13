"""Rebuild the holdout NAV and drawdown comparison from frozen net returns."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, dates as mdates, ticker
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results'


def plot_holdout():
    selection = json.loads((OUT / 'selection.json').read_text())
    winner = selection['winner']
    series = [winner, 'MATCH', 'QQQ', 'TQQQ']
    daily = pd.read_csv(OUT / 'holdout_returns.csv', index_col='Date', parse_dates=True)[series]
    nav = 100_000 * (1.0 + daily).cumprod()
    # Pre-trade anchor one instant before the opening position is established.
    nav.loc[nav.index[0] - pd.Timedelta(seconds=1)] = 100_000
    nav = nav.sort_index()
    dd = nav / nav.cummax() - 1
    colors = ['#006C6C', '#A75225', '#305C9A', '#757980']
    labels = [f'{winner}  ·  volatility sizing',
              f"Static  ·  {100*selection['match_weight']:.1f}% TQQQ", 'QQQ buy-and-hold', 'TQQQ buy-and-hold']
    plt.rcParams.update({'font.family':'DejaVu Sans','axes.unicode_minus':True,'font.size':10,
                         'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
                         'axes.spines.bottom':False,'text.color':'#15262E','xtick.color':'#52616A',
                         'ytick.color':'#52616A','axes.labelcolor':'#52616A'})
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(10,7.2), height_ratios=[1.5,1])
    fig.subplots_adjust(left=.09, right=.975, bottom=.12, top=.81, hspace=.32)
    fig.text(.09,.95,'TQQQ allocation in the historical holdout',size=19,weight='bold')
    fig.text(.09,.905,'January 2018 – December 2025    |    $100,000 initial capital    |    5 bp per dollar traded',
             size=10, color='#435863')
    for ax, frame in zip(axes, [nav, dd]):
        for i, code in enumerate(series):
            ax.plot(frame.index,frame[code],label=labels[i],color=colors[i],
                    linewidth=1.65 if i==0 else 1.0,alpha=1 if i==0 else .87,zorder=5-i)
        ax.grid(axis='y',color='#DBE1E4',linewidth=.65)
        ax.set_axisbelow(True)
        ax.tick_params(length=0,pad=5)
        ax.margins(x=0)
    axes[0].legend(loc='lower left', bbox_to_anchor=(-.003,1.095),borderaxespad=0,
                   ncol=4,frameon=False,handlelength=1.8,fontsize=9,columnspacing=1.4)
    axes[0].set_title('Net account value   ·   log scale',loc='left',fontsize=11,weight='bold')
    axes[0].set_yscale('log')
    candidate_ticks = np.array([25,50,75,100,150,250,500,750,1000,1500,2500,5000]) * 1000
    lo, hi = axes[0].get_ylim()
    axes[0].yaxis.set_major_locator(ticker.FixedLocator(candidate_ticks[(candidate_ticks > lo) & (candidate_ticks < hi)]))
    axes[0].yaxis.set_major_formatter(ticker.FuncFormatter(lambda v,_: f'${v/1000:g}k' if v<1e6 else f'${v/1e6:g}m'))
    axes[0].yaxis.set_minor_locator(ticker.NullLocator())
    axes[1].set_title('Drawdown from prior peak',loc='left',fontsize=11,weight='bold')
    axes[1].set_ylim(-.86,.04)
    axes[1].yaxis.set_major_locator(ticker.MultipleLocator(.2))
    axes[1].yaxis.set_major_formatter(ticker.PercentFormatter(1,0))
    axes[1].axhline(-.45,color='#353F46',ls=(0,(4,3)),lw=.85,zorder=1)
    axes[1].text(.006,-.445,'45% drawdown limit',transform=axes[1].get_yaxis_transform(),
                 va='bottom',fontsize=8,color='#353F46',bbox={'facecolor':'white','edgecolor':'none','pad':1.5})
    ticks = pd.to_datetime([f'{y}-01-02' for y in range(daily.index[0].year, daily.index[-1].year+1)])
    axes[1].set_xticks(ticks)
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    fig.text(.09,.045,'Daily total returns include fund distributions. Static weights reset monthly. Source: frozen study dataset.',
             size=8.5,color='#52616A')
    fig.savefig(OUT / 'holdout.png',dpi=180,facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    plot_holdout()
